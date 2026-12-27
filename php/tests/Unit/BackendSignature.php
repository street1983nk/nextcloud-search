<?php

declare(strict_types=1);

namespace OCA\Findling\Tests\Unit;

use OCA\Findling\AppInfo\Application;
use OCA\Findling\Service\BackendCallerService;
use Psr\Container\ContainerInterface;
use Psr\Log\LoggerInterface;

/**
 * AppAPI as the container routes see it: the secret it holds for the backend,
 * and the two headers of a request that knows that secret.
 */
final class BackendSignature {
	public const SECRET = 'the:secret of the backend';

	/** The headers of a request by an ExApp of this id, as getHeader() answers them. */
	public static function headers(string $appId, string $secret = self::SECRET): \Closure {
		$headers = ['EX-APP-ID' => $appId, 'AUTHORIZATION-APP-API' => base64_encode('alice:' . $secret)];

		return static fn (string $name): string => $headers[$name] ?? '';
	}

	/** The real check over an AppAPI that holds this secret, or no backend at all for null. */
	public static function check(LoggerInterface $logger, ?string $secret = self::SECRET): BackendCallerService {
		return self::over($logger, new class($secret) {
			public function __construct(
				private ?string $secret,
			) {
			}

			public function getExApp(string $appId): ?object {
				if ($appId !== Application::BACKEND_APP_ID || $this->secret === null) {
					return null;
				}

				return new class($this->secret) {
					public function __construct(
						private string $secret,
					) {
					}

					public function getSecret(): string {
						return $this->secret;
					}
				};
			}
		});
	}

	/** The real check over whatever stands in for the ExAppService of AppAPI; null is an AppAPI that is not there. */
	public static function over(LoggerInterface $logger, ?object $exApps): BackendCallerService {
		return new BackendCallerService(new class($exApps) implements ContainerInterface {
			public function __construct(
				private ?object $exApps,
			) {
			}

			public function has(string $id): bool {
				return $this->exApps !== null && $id === 'OCA\\AppAPI\\Service\\ExAppService';
			}

			public function get(string $id): object {
				if (!$this->has($id)) {
					throw new class('not found') extends \RuntimeException implements \Psr\Container\NotFoundExceptionInterface {
					};
				}

				return $this->exApps;
			}
		}, $logger);
	}
}
