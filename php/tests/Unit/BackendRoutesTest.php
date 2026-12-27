<?php

declare(strict_types=1);

namespace OCA\Findling\Tests\Unit;

use OC\AppFramework\Http\Request;
use OCA\Findling\AppInfo\Application;
use OCA\Findling\Service\BackendCallerService;
use OCP\AppFramework\Controller;
use OCP\AppFramework\Http;
use OCP\AppFramework\Http\Attribute\ExAppRequired;
use OCP\AppFramework\Http\Attribute\ExAppRequired as Backend;
use OCP\AppFramework\Http\DataResponse;
use OCP\IConfig;
use OCP\IRequest;
use OCP\IRequestId;
use PHPUnit\Framework\Attributes\CoversClass;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;
use Psr\Log\LoggerInterface;

/**
 * Every route the server opens to an ExApp, found the way the server finds it:
 * the attribute under any name or the annotation in the docblock, on any method
 * of any controller. Whoever adds one gets it judged here without naming it.
 * Gate B (backend/tests/test_php_trust_boundary.py) reads the same in the text;
 * this test asks PHP and looks at the answers.
 *
 * The requests are the real class of the server, so the test also shows that
 * the headers arrive where the check looks for them.
 */
#[CoversClass(BackendCallerService::class)]
final class BackendRoutesTest extends TestCase {
	private const ROUTES = [
		'GatewayController::getFileContents',
		'ProfileController::profile',
		'QueueController::acknowledgeDocuments',
		'QueueController::documentStats',
		'QueueController::getDocuments',
		'QueueController::requeue',
		'QueueController::topUpDocuments',
		'QueueController::unlockDocuments',
		'ReconcileController::docKeys',
		'ReconcileController::filesSlice',
		'ReconcileController::goneStorages',
		'ReconcileController::mounts',
	];
	private const COOKIES = ['oc_sessionPassphrase' => 'x', 'ocabcdef' => 'y'];

	/** @return list<class-string> */
	private static function controllers(): array {
		$root = dirname(__DIR__, 2) . '/lib/Controller';
		$classes = [];
		/** @var \SplFileInfo $file */
		foreach (new \RecursiveIteratorIterator(new \RecursiveDirectoryIterator($root, \FilesystemIterator::SKIP_DOTS)) as $file) {
			$class = 'OCA\\Findling\\Controller\\' . strtr(substr($file->getPathname(), strlen($root) + 1, -4), '/', '\\');
			if ($file->getExtension() === 'php' && class_exists($class)) {
				$classes[] = $class;
			}
		}

		return $classes;
	}

	/**
	 * @param class-string $class
	 * @return list<\ReflectionMethod>
	 */
	private static function exAppMethods(string $class): array {
		return array_values(array_filter(
			(new \ReflectionClass($class))->getMethods(),
			static fn (\ReflectionMethod $method): bool => $method->getAttributes(ExAppRequired::class) !== []
				|| preg_match('/@\s*ExAppRequired/i', (string)$method->getDocComment()) === 1,
		));
	}

	/** @return array<string, array{class-string, string}> */
	public static function routes(): array {
		$routes = [];
		foreach (self::controllers() as $class) {
			foreach (self::exAppMethods($class) as $method) {
				$routes[(new \ReflectionClass($class))->getShortName() . '::' . $method->getName()] = [$class, $method->getName()];
			}
		}

		return $routes;
	}

	/**
	 * A request as the server builds it out of $_SERVER and $_COOKIE.
	 *
	 * @param array<string, string> $cookies
	 */
	private function request(string $appId, string $authorization, array $cookies = []): IRequest {
		$server = ['HTTP_EX_APP_ID' => $appId, 'HTTP_AUTHORIZATION_APP_API' => $authorization];
		if ($cookies !== []) {
			$server['HTTP_COOKIE'] = http_build_query($cookies, '', '; ');
		}

		return new Request(
			['server' => $server, 'cookies' => $cookies, 'method' => 'POST'],
			$this->createMock(IRequestId::class),
			$this->createMock(IConfig::class),
		);
	}

	/**
	 * The controller with nothing but the request, the logger and the check: a
	 * route that touches anything else first dies on an uninitialised property.
	 *
	 * @param class-string $class
	 */
	private function bare(string $class, IRequest $request, ?BackendCallerService $check = null): Controller {
		$logger = $this->createMock(LoggerInterface::class);
		$reflection = new \ReflectionClass($class);
		$controller = $reflection->newInstanceWithoutConstructor();
		self::assertInstanceOf(Controller::class, $controller);
		$reflection->getProperty('request')->setValue($controller, $request);
		$reflection->getProperty('logger')->setValue($controller, $logger);
		$reflection->getProperty('backendCaller')->setValue($controller, $check ?? BackendSignature::check($logger));

		return $controller;
	}

	/** @param class-string $class */
	private function answer(string $class, string $method, Controller $controller): mixed {
		$route = new \ReflectionMethod($class, $method);
		$arguments = [];
		foreach ($route->getParameters() as $parameter) {
			if ($parameter->isOptional()) {
				break;
			}
			$arguments[] = match ((string)$parameter->getType()) {
				'int' => 1,
				'string' => 'x',
				'array' => [],
				'bool' => false,
				default => null,
			};
		}

		return $route->invokeArgs($controller, $arguments);
	}

	/** @return array<string, array{string, string}> app id and authorization header */
	private static function strangers(): array {
		$own = Application::BACKEND_APP_ID;

		return [
			'no id' => ['', base64_encode('alice:' . BackendSignature::SECRET)],
			'another app' => ['other_app', base64_encode('alice:its own secret')],
			'our id, a wrong secret' => [$own, base64_encode('alice:its own secret')],
			'our id, no secret' => [$own, base64_encode('alice:')],
			'our id, no colon' => [$own, base64_encode('alice')],
			'our id, no header' => [$own, ''],
			'our id, not base64' => [$own, '%%%'],
			'our id, the secret in the place of the user' => [$own, base64_encode(BackendSignature::SECRET . ':x')],
			'our id, the secret with more behind it' => [$own, base64_encode('alice:' . BackendSignature::SECRET . 'x')],
		];
	}

	public function testTheRoutesOfTheContainerAreAllThereIs(): void {
		$names = array_keys(self::routes());
		sort($names);
		self::assertSame(self::ROUTES, $names);
	}

	/** @param class-string $class */
	#[DataProvider('routes')]
	public function testEveryExAppRouteRefusesAStranger(string $class, string $method): void {
		foreach (self::strangers() as $who => [$appId, $authorization]) {
			foreach ([[], self::COOKIES] as $cookies) {
				$response = $this->answer($class, $method, $this->bare($class, $this->request($appId, $authorization, $cookies)));

				self::assertInstanceOf(DataResponse::class, $response, $who);
				self::assertSame(Http::STATUS_FORBIDDEN, $response->getStatus(), $who);
				self::assertSame(['error' => 'This route is reserved for the Findling backend.'], $response->getData(), $who);
			}
		}
	}

	/**
	 * Without this a check that refuses everybody would pass the test above. A
	 * released backend keeps the session cookie, so it has to pass with one.
	 *
	 * @param class-string $class
	 */
	#[DataProvider('routes')]
	public function testTheBackendPassesWithAndWithoutACookie(string $class, string $method): void {
		foreach ([[], self::COOKIES] as $cookies) {
			$request = $this->request(Application::BACKEND_APP_ID, base64_encode('alice:' . BackendSignature::SECRET), $cookies);
			$controller = $this->bare($class, $request);

			self::assertNull((new \ReflectionMethod($class, 'rejectForeignCaller'))->invoke($controller));
		}
	}

	/**
	 * An AppAPI that cannot be asked lets nobody in, and says so with the status
	 * the container takes for an outage, not with one about a file.
	 *
	 * @param class-string $class
	 */
	#[DataProvider('routes')]
	public function testAnAppApiThatCannotBeAskedLetsNobodyIn(string $class, string $method): void {
		$broken = [
			'no such class' => null,
			'no such method' => new \stdClass(),
			'no such backend' => new class {
				public function getExApp(string $appId): ?object {
					return null;
				}
			},
			'an empty secret' => new class {
				public function getExApp(string $appId): object {
					return new class {
						public function getSecret(): string {
							return '';
						}
					};
				}
			},
			'a secret that is no string' => new class {
				public function getExApp(string $appId): object {
					return new class {
						public function getSecret(): ?string {
							return null;
						}
					};
				}
			},
		];
		foreach ($broken as $case => $exApps) {
			foreach ([BackendSignature::SECRET, ''] as $secret) {
				$logger = $this->createMock(LoggerInterface::class);
				$logger->expects(self::once())->method('error');
				$request = $this->request(Application::BACKEND_APP_ID, base64_encode('alice:' . $secret));
				$response = $this->answer($class, $method, $this->bare($class, $request, BackendSignature::over($logger, $exApps)));

				self::assertInstanceOf(DataResponse::class, $response, $case);
				self::assertSame(Http::STATUS_SERVICE_UNAVAILABLE, $response->getStatus(), $case);
			}
		}
	}

	/** No secret in the log, neither the one that was sent nor the one AppAPI holds. */
	public function testTheLogNamesTheReasonAndNoSecret(): void {
		$logged = [];
		$logger = $this->createMock(LoggerInterface::class);
		$logger->expects(self::exactly(2))->method('warning')->willReturnCallback(
			static function (string|\Stringable $message, array $context = []) use (&$logged): void {
				$logged[] = $context;
				self::assertStringNotContainsString('secret', $message . json_encode($context));
			},
		);
		$check = BackendSignature::check($logger);
		$check->refusal($this->request('other_app', base64_encode('alice:its own secret')));
		$check->refusal($this->request(Application::BACKEND_APP_ID, base64_encode('alice:its own secret')));

		self::assertSame([
			['app' => 'other_app', 'reason' => 'app'],
			['app' => Application::BACKEND_APP_ID, 'reason' => 'signature'],
		], $logged);
	}

	/** The finder against every spelling PHP or the server accepts. */
	public function testEverySpellingOfARouteIsFound(): void {
		$staged = new class {
			/**
			 * @ExAppRequired
			 */
			public function annotation(): void {
			}

			#[ExAppRequired]
			#[\OCP\AppFramework\Http\Attribute\ApiRoute(
				verb: 'GET',
				url: '/staged',
			)]
			public function severalLines(): void {
			}

			#[ExAppRequired]
			/** Between the attribute and the method. */
			public function docblockBetween(): void {
			}

			#[Backend]
			final public function alias(): void {
			}

			public function none(): void {
			}
		};

		self::assertSame(
			['annotation', 'severalLines', 'docblockBetween', 'alias'],
			array_map(static fn (\ReflectionMethod $method): string => $method->getName(), self::exAppMethods($staged::class)),
		);
	}
}
