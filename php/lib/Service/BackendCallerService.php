<?php

declare(strict_types=1);

namespace OCA\Findling\Service;

use OCA\Findling\AppInfo\Application;
use OCP\AppFramework\Http;
use OCP\AppFramework\Http\DataResponse;
use OCP\IRequest;
use Psr\Container\ContainerInterface;
use Psr\Log\LoggerInterface;

/**
 * The one check behind every route of the container: is this very request
 * signed by the backend of this app?
 *
 * ExAppRequired does not answer that. It asks the session whether some ExApp
 * has been authenticated in it, and the EX-APP-ID header is what the caller
 * wrote. Neither says who sent the request at hand, and AppAPI offers no public
 * call that does. So the secret in the request is compared with the one AppAPI
 * holds for the backend, the comparison AppAPI makes itself in
 * AppAPIService::validateExAppRequestToNC (read on 33, 34 and 35).
 *
 * Cookies play no part on purpose. The backend keeps the session cookie of the
 * server, as every released one does, and that has to stay allowed: the two
 * apps are updated one after the other, and a backend without the cookie would
 * leave one session behind on the server for every file it fetches.
 *
 * OCA\AppAPI\Service\ExAppService is not public API. When it cannot be asked,
 * nobody is let through, and the answer is 503 and not 403: the container reads
 * 503 as an outage and tries again, while a 403 of the content gateway would be
 * taken for a statement about the file.
 *
 * What it does not ask is whether the backend is enabled. AppAPI does when it
 * authenticates, and not again for a session it already knows: a backend that
 * was disabled and still holds its session and its secret passes here.
 */
final class BackendCallerService {
	private const APP_API_EX_APPS = 'OCA\\AppAPI\\Service\\ExAppService';

	public function __construct(
		private ContainerInterface $container,
		private LoggerInterface $logger,
	) {
	}

	/** Null for the backend of this app, else the answer to return at once. */
	public function refusal(IRequest $request): ?DataResponse {
		$callerAppId = $request->getHeader('EX-APP-ID');
		if ($callerAppId !== Application::BACKEND_APP_ID) {
			return $this->refuse($callerAppId, 'app');
		}

		$expected = $this->backendSecret();
		if ($expected === null) {
			$this->logger->error('Findling: AppAPI does not name the secret of the backend, so no request of the backend can be verified');

			return new DataResponse(
				['error' => 'The caller could not be verified.'],
				Http::STATUS_SERVICE_UNAVAILABLE,
			);
		}

		// base64 of "user:secret", split at the first colon as AppAPI does it.
		$credential = explode(':', (string)base64_decode($request->getHeader('AUTHORIZATION-APP-API')), 2);
		if (!hash_equals($expected, $credential[1] ?? '')) {
			return $this->refuse($callerAppId, 'signature');
		}

		return null;
	}

	private function refuse(string $callerAppId, string $reason): DataResponse {
		$this->logger->warning('Findling: a route of the backend refused a caller', ['app' => $callerAppId, 'reason' => $reason]);

		return new DataResponse(
			['error' => 'This route is reserved for the Findling backend.'],
			Http::STATUS_FORBIDDEN,
		);
	}

	/** The secret AppAPI holds for the backend, null when it cannot be read. */
	private function backendSecret(): ?string {
		try {
			$secret = $this->container->get(self::APP_API_EX_APPS)->getExApp(Application::BACKEND_APP_ID)?->getSecret();
		} catch (\Throwable $e) {
			// The class only: a trace could carry what AppAPI holds.
			$this->logger->debug('Findling: AppAPI could not be asked for the backend', ['error' => $e::class]);

			return null;
		}

		return is_string($secret) && $secret !== '' ? $secret : null;
	}
}
