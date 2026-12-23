# Phase 48: Upstream-Prüfung zur Wiederherstellung in Team Folders

> **HALTEBEDINGUNG (b) TRIFFT ZU. Die Planung hält an und berichtet zuerst (D-20).**
>
> groupfolders sendet `NodeRestoredEvent` und `BeforeNodeRestoredEvent` bei der Wiederherstellung schon selbst: auf master seit PR #5287 (gemergt 2026-12-07), auf den Zweigen stable33, stable34 und stable35 seit den Backports #5325, #5326 und #5327 (gemergt 2026-12-10). Keine veröffentlichte Version enthält das bisher: die neuesten Releases 21.0.17, 22.0.8 und 23.0.3 stammen vom 2026-12-04 und liegen vor diesen Merges (GitHub-Releases und App Store, abgefragt am 2026-12-23). Der Fehler ist upstream gemeldet (groupfolders #5218, geschlossen als erledigt) und behoben, aber noch nicht ausgeliefert.
>
> Haltebedingung (a) trifft für NC 33 bis 35 nicht zu: in allen drei veröffentlichten Versionen sendet groupfolders den Hook `post_restore` selbst. Sie trifft aber für das kommende Nextcloud 36 zu: groupfolders master sendet den Hook nicht mehr (Commit 1cb11ef2dc, 2026-12-21), und Server master wirft beim Anmelden an diesen Hook eine `RuntimeException`.
>
> Zusätzlich, für den geplanten Weg entscheidend: nach dem Quelltext erreicht ein Hook-Listener, der in `boot()` angemeldet wird, eine Wiederherstellung über WebDAV (also aus der Oberfläche) nicht, weil `remote.php` die Companion-App ohne `<types>` nicht lädt. Gemessen hat das niemand.

## Stand

Geprüft am 2026-12-23. Alles unten stammt aus diesen Quellen; nichts wurde ausgeführt, keine Instanz gestartet.

| Repository | Tag oder Zweig | Commit | Bezug |
|---|---|---|---|
| nextcloud/groupfolders | v21.0.17 | aa561d79a355917e5866f5889ba91fd9215506bd | flacher Klon, `info.xml` Zeile 44: `<nextcloud min-version="33" max-version="33" />` |
| nextcloud/groupfolders | v22.0.8 (gemessene Version) | c44d24dc1471be601d7537477d7fca36d7ca5ed4 | flacher Klon, `info.xml` Zeile 44: `<nextcloud min-version="34" max-version="34" />` |
| nextcloud/groupfolders | v23.0.3 | 666bce38916b12268b8a3730215cd07359a38f83 | flacher Klon, `info.xml` Zeile 44: `<nextcloud min-version="35" max-version="35" />` |
| nextcloud/groupfolders | master (24.0.0-dev.0) | af643f44298a37a785001ebfe4c361b7b1d73fa4 | flacher Klon, `info.xml` Zeile 44: `<nextcloud min-version="36" max-version="36" />`; master steht für das, was nach 35 kommt, ein Nextcloud 36 ist nicht veröffentlicht |
| nextcloud/groupfolders | stable33 / stable34 / stable35 | ee4447ac / df8b7e9a / ae94cacc | einzelne Dateien per raw.githubusercontent.com, Stand der Zweige vom 2026-12-21; `info.xml` trägt dort noch 21.0.17 / 22.0.8 / 23.0.3 |
| nextcloud/server | v33.0.12 | e164da6c6b615a4f820f17560c5987bdd396bed5 | dünner Teilklon, `version.php`: `$OC_VersionString = '33.0.12';` |
| nextcloud/server | v34.0.3 (gemessene Version) | b11c68e25d6030187e02477d3d82013405f62965 | dünner Teilklon, `$OC_VersionString = '34.0.3';` |
| nextcloud/server | v34.0.7 | 3fe28c7862d1243afea81b1f086ddb09d33e3c11 | dünner Teilklon, `$OC_VersionString = '34.0.7';` |
| nextcloud/server | v35.0.4 | 35fbfa08a0a68ab6eb940aaec12356160acebf82 | dünner Teilklon, `$OC_VersionString = '35.0.4';` |
| nextcloud/server | master | a8eaa3f0bf27244304b77f9e3ee431ee7484cbef | dünner Teilklon, `$OC_VersionString = '36.0.0 dev';` |
| nextcloud/activity | stable33 / stable34 / stable35 / master | 0a656d91 / 17ad706d / 1fe15a82 / a1181773 | einzelne Dateien per raw.githubusercontent.com |
| nextcloud/files_fulltextsearch | v33.0.2 / v34.0.3 / v35.0.2 / master | 8c1e606c / 53aa1042 / 36b26dfd / 27c57cfa | einzelne Dateien per raw.githubusercontent.com |
| nextcloud/context_chat | v5.6.0 / main | b8383e48 / 15c7171a | einzelne Dateien per raw.githubusercontent.com |
| nextcloud/documentation | master | 574563da | `developer_manual/release_notes/critical_changes.rst` per raw.githubusercontent.com |

Die Paarung „neueste Version je Nextcloud“ ist geprüft: die Server-Releases v33.0.12, v34.0.7 und v35.0.4 sind die neuesten (GitHub-Releases vom 2026-12-10), und der App Store nennt für diese drei Plattformen als neueste groupfolders-Version 21.0.17, 22.0.8 und 23.0.3 (alle 2026-12-04). Die API-Rohantworten liegen unter `C:/Users/Student/AppData/Local/Temp/claude/s/904982359172/scratchpad/upstream/api/`.

Die gemessene Version war groupfolders 22.0.8 auf Nextcloud 34.0.3 (47-VOLLTEST.md, B-47-19-01). Für die Wiederherstellung ist der Code von files_trashbin in 34.0.3 und 34.0.7 an den hier zitierten Stellen zeilengleich (dieselben Zeilennummern 583, 603, 607 in `Trashbin.php`).

## Frage 1: Stimmt die Beschreibung aus 47-19, und wer sendet den Hook?

**Befund.** Die Beschreibung aus 47-19 stimmt im Kern für groupfolders 22.0.8: `restoreItem()` verschiebt auf der Speicherschicht und löst kein Ereignis der Node-Schicht und kein `NodeRestoredEvent` aus. Den Hook `post_restore` sendet **groupfolders selbst** (`TrashBackend.php` Zeile 201 bis 208), nicht files_trashbin; `Trashbin::restore` liegt auf diesem Weg gar nicht. Zwei Aussagen aus 47-19 sind zu korrigieren: (1) „Genau ein Signal bleibt übrig“ stimmt nur für Hooks und Ereignisse der Node- und Papierkorbschicht; die Cache-Schicht sendet nach dem Quelltext auf demselben Weg ein `CacheEntry*Event`. (2) Ob ein Listener auf den Hook den Weg aus der Oberfläche überhaupt erreicht, hängt davon ab, wo er angemeldet wird (siehe Folgen).

**Aufrufkette** (server v34.0.3, groupfolders v22.0.8): Die Oberfläche schickt ein WebDAV-`MOVE` nach `dav/trashbin/<uid>/restore/<name>`; `RestoreFolder::moveInto` ruft `restore()` des Papierkorb-Knotens; `AbstractTrash::restore` ruft `TrashManager::restoreItem`; der reicht ohne eigenes Ereignis an das Backend des Eintrags weiter; für Team Folders ist das `OCA\GroupFolders\Trash\TrashBackend`.

**Belege.**

server v34.0.3, `apps/files_trashbin/src/files_actions/restoreAction.ts:45-47`:
```ts
			const destination = generateRemoteUrl(encodePath(`dav/trashbin/${getCurrentUser()!.uid}/restore/${node.basename}`))
			await axios.request({
				method: 'MOVE',
```

server v34.0.3, `apps/files_trashbin/lib/Sabre/RestoreFolder.php:63-68`:
```php
	public function moveInto($targetName, $sourcePath, INode $sourceNode): bool {
		if (!($sourceNode instanceof ITrash)) {
			return false;
		}

		return $sourceNode->restore();
```

server v34.0.3, `apps/files_trashbin/lib/Sabre/AbstractTrash.php:94-96`:
```php
	public function restore(): bool {
		$this->trashManager->restoreItem($this->data);
		return true;
```

server v34.0.3, `apps/files_trashbin/lib/Trash/TrashManager.php:61-62` und `71-72`:
```php
	private function getBackendForItem(ITrashItem $item) {
		return $item->getTrashBackend();
```
```php
	public function restoreItem(ITrashItem $item) {
		return $this->getBackendForItem($item)->restoreItem($item);
```

groupfolders v22.0.8, `appinfo/info.xml:88-90` (Anmeldung des Backends):
```xml
	<trash>
		<backend for="OCA\GroupFolders\Mount\GroupFolderStorage">OCA\GroupFolders\Trash\TrashBackend</backend>
	</trash>
```

groupfolders v22.0.8, `lib/Trash/TrashBackend.php:129-130`, `148`, `190-191`, `200-208`:
```php
		$user = $item->getUser();
		$userFolder = $this->rootFolder->getUserFolder($user->getUID());
```
```php
		$targetFolder = $userFolder->get($item->getGroupFolderMountPoint());
```
```php
			$targetStorage->moveFromStorage($trashStorage, $trashLocation, $targetLocation);
			$targetStorage->getUpdater()->renameFromStorage($trashStorage, $trashLocation, $targetLocation);
```
```php
		$this->trashManager->removeItem($folderId, $item->getName(), $item->getDeletedTime());
		\OCP\Util::emitHook(
			'\OCA\Files_Trashbin\Trashbin',
			'post_restore',
			[
				'filePath' => '/' . $item->getGroupFolderMountPoint() . '/' . $originalLocation,
				'trashPath' => $item->getPath(),
			],
		);
```

In ganz `lib/` von groupfolders v22.0.8 gibt es außer dieser Stelle kein `emitHook`, kein `NodeRestoredEvent` und kein `connectHook`; `dispatchTyped` kommt nur für `CriticalActionPerformedEvent` und die Versions-Ereignisse vor (Suche über `lib/` dieses Klons).

Cache-Schicht, server v34.0.3, `lib/private/Files/Cache/Cache.php:845-859` (Ende von `moveFromCache`, das `Updater::renameFromStorage` über `Cache::move` oder `moveFromCache` erreicht, `Updater.php:139-143`):
```php
			if ($sourceCache->getNumericStorageId() !== $this->getNumericStorageId()) {
				Server::get(IUserMountCache::class)->clear();

				$event = new CacheEntryRemovedEvent($this->storage, $sourcePath, $sourceId, $sourceCache->getNumericStorageId());
				$this->eventDispatcher->dispatchTyped($event);
				$this->eventDispatcher->dispatchTyped(new CacheEntriesRemovedEvent([$event]));

				$event = new CacheEntryInsertedEvent($this->storage, $targetPath, $sourceId, $this->getNumericStorageId());
				$this->eventDispatcher->dispatch(CacheInsertEvent::class, $event);
				$this->eventDispatcher->dispatchTyped($event);
			} else {
				$event = new CacheEntryUpdatedEvent($this->storage, $targetPath, $sourceId, $this->getNumericStorageId());
				$this->eventDispatcher->dispatch(CacheUpdateEvent::class, $event);
				$this->eventDispatcher->dispatchTyped($event);
			}
```

Zum Vergleich der gewöhnliche Papierkorb, server v34.0.3, `apps/files_trashbin/lib/Trashbin.php:531`, `583`, `603`, `607`:
```php
		$user = OC_User::getUser();
```
```php
		$event = new BeforeNodeRestoredEvent($sourceNode, $targetNode, $run);
```
```php
			Util::emitHook('\OCA\Files_Trashbin\Trashbin', 'post_restore', ['filePath' => $targetPath, 'trashPath' => $sourcePath]);
```
```php
			$event = new NodeRestoredEvent($sourceNode, $targetNode);
```

Zum Löschen (47-19: „kommt an, weil sein Weg über `View::unlink()` läuft“): server v34.0.3, `lib/private/Files/Node/HookConnector.php:54` und `125`, `apps/files_trashbin/lib/Storage.php:141`:
```php
		Util::connectHook('OC_Filesystem', 'post_delete', $this, 'postDelete');
```
```php
		$event = new NodeDeletedEvent($node);
```
```php
			$isMovedToTrash = $this->trashManager->moveToTrash($this, $path);
```

**Signale auf dem Team-Folder-Weg in groupfolders 22.0.8, nach dem Quelltext:**

| Signal | gesendet? | Beleg |
|---|---|---|
| Hook `\OCA\Files_Trashbin\Trashbin::post_restore` | ja, von groupfolders | `TrashBackend.php:201-208` |
| `OCA\Files_Trashbin\Events\BeforeNodeRestoredEvent` | nein | kein Vorkommen in `lib/` von v22.0.8 |
| `OCA\Files_Trashbin\Events\NodeRestoredEvent` | nein | kein Vorkommen in `lib/` von v22.0.8 |
| `OCP\Files\Events\Node\*` (Created, Renamed, Written, Touched) | nein | `restoreItem` geht nicht über `View` oder Node-API; Speicherschicht ohne Hooks (`lib/private/Files/Storage/` enthält `emitHook` nur in `DAV.php`) |
| `OCP\Files\Cache\CacheEntryInsertedEvent` + `CacheEntryRemovedEvent`, oder `CacheEntryUpdatedEvent` | nach dem Quelltext ja, je nach numerischer Storage-ID von Papierkorb und Ordner | `Cache.php:845-859`; welcher Zweig greift und ob der Weg ihn wirklich erreicht (Jail-Wrapper, Objektspeicher in `Updater.php:186`, Sharding in `Cache.php:738-744`), ist nicht gemessen |

**Parameter des Hooks.** `filePath` ist `'/' . <Einhängepunkt des Team Folders> . '/' . <ursprünglicher Ort im Ordner>`, also relativ zum Dateiordner des wiederherstellenden Nutzers (`/<uid>/files`), genau wie im gewöhnlichen Papierkorb; anders als dort wird er nicht durch `Filesystem::normalizePath` geführt. `trashPath` ist `$item->getPath()`, also `fileInfo->getPath()` (server v34.0.3, `apps/files_trashbin/lib/Trash/TrashItem.php:82-83`), der absolute Pfad des Knotens im Papierkorb-Einhängepunkt `'/' . $uid . '/files_trashbin/groupfolders/' . $folderId` (groupfolders v22.0.8, `TrashBackend.php:398`); im gewöhnlichen Papierkorb ist `trashPath` dagegen relativ zu `files_trashbin/files/`. Einen Nutzer-Schlüssel trägt der Hook in keinem der beiden Wege. Gesendet wird er synchron in der Anfrage des wiederherstellenden Nutzers (`$item->getUser()`, Zeile 129), nach dem Verschieben, nach der Cache-Aktualisierung und nach dem Löschen der Papierkorb-Zeile. Die genaue Form von `trashPath` ist aus dem Quelltext abgeleitet und nicht gemessen.

**Sicherheit der Aussage:** aus Quelltext belegt (groupfolders v22.0.8, server v34.0.3). Von uns gemessen mit groupfolders 22.0.8 auf NC 34.0.3 ist nur die Wirkung (Datei bleibt unauffindbar), nicht welches Signal ankommt. Nicht geprüft: welches `CacheEntry*Event` tatsächlich fällt und ob ein Listener auf den Hook in einer WebDAV-Anfrage aufgerufen wird.

## Frage 2: Gilt das noch, in 21, 22, 23 und auf master?

**Befund.** In den veröffentlichten Versionen 21.0.17, 22.0.8 und 23.0.3 ist `restoreItem()` bis auf zwei unerhebliche Stellen gleich (v21 baut den Ausweichnamen über eine Hilfsfunktion, v23 sagt in einer Fehlermeldung „group folder“ statt „Team folder“); alle drei senden nur den Hook. Seit PR #5287 (gemergt 2026-12-07 auf master) sendet groupfolders `BeforeNodeRestoredEvent` und `NodeRestoredEvent` selbst; die Backports #5325 (stable33), #5326 (stable34) und #5327 (stable35) sind am 2026-12-10 gemergt und behalten den Hook zusätzlich. Auf master hat Commit 1cb11ef2dc („Stop emitting the legacy post_restore hook“, 2026-12-21) den Hook entfernt. Keine veröffentlichte Version enthält die Ereignisse.

Den Hook selbst hatte groupfolders mit PR #2641 eingeführt (gemergt 2023-12-21, Text: „With this restore correctly appears in activity application.“); welche Release ihn zuerst trug, ist nicht ermittelt.

**Belege.**

Zeilen des Hooks je Release (eigene Suche in den Klonen): v21.0.17 `lib/Trash/TrashBackend.php:200` und `204-205`, v22.0.8 `:201` und `205-206`, v23.0.3 `:201` und `205-206`, jeweils wörtlich:
```php
				'filePath' => '/' . $item->getGroupFolderMountPoint() . '/' . $originalLocation,
				'trashPath' => $item->getPath(),
```

groupfolders master af643f44, `lib/Trash/TrashBackend.php:208-213`, `227`, `230`, `239` (kein `emitHook` mehr in der Datei):
```php
		if (class_exists(BeforeNodeRestoredEvent::class)) {
			try {
				$this->eventDispatcher->dispatchTyped(new BeforeNodeRestoredEvent($node, $targetNode, $run));
			} catch (AbortedEventException) {
				return;
			}
```
```php
		$this->trashManager->removeItem($folderId, $item->getName(), $item->getDeletedTime());
```
```php
		if (class_exists(NodeRestoredEvent::class)) {
```
```php
			$this->eventDispatcher->dispatchTyped(new NodeRestoredEvent($node, $targetNode));
```

groupfolders stable34 df8b7e9a, `lib/Trash/TrashBackend.php:227-229`, `236-237`, `246`:
```php
		\OCP\Util::emitHook(
			'\OCA\Files_Trashbin\Trashbin',
			'post_restore',
```
```php
		// Typed event as dispatched by the server trashbin. The hook above is kept for existing listeners.
		if (class_exists(NodeRestoredEvent::class)) {
```
```php
			$this->eventDispatcher->dispatchTyped(new NodeRestoredEvent($node, $targetNode));
```
stable33 ee4447ac und stable35 ae94cacc tragen dieselben Zeilen (Hook ab 226 beziehungsweise 227, Ereignis in 245 beziehungsweise 246).

Commit 58cdfe378a (Anupam Kumar, 2026-11-25), Nachricht:
```
fix(trash): dispatch NodeRestoredEvent when restoring items

Group folder trashbin restores only emitted the legacy post_restore hook,
which listeners loaded lazily (e.g. on WebDAV requests) never see.
Dispatch the typed event like the server trashbin does keeping the hook
as before.
```

PR #5287, Beschreibung:
```
Group folder trashbin restores only emitted the legacy post_restore hook, which listeners loaded lazily (e.g. on WebDAV requests) never see even with a hook registration since only a few selected apps are loaded in DAV requests.
This dispatches the typed event like the server trashbin does keeping the hook as before.

fixes: #5218 
```

Commit 1cb11ef2dc (Carl Schwan, 2026-12-21), Nachricht:
```
fix(trash): Stop emitting the legacy post_restore hook

Server no longer emits or allows listening to the trash bin hooks,
NodeRestoredEvent replaces them.
```

Release-Stand: GitHub `compare` zwischen Release und Merge-Commit des Backports meldet `v21.0.17...c1e1304b status ahead ahead 10 behind 0`, `v22.0.8...4db69d8b status ahead ahead 14 behind 0`, `v23.0.3...dc0b549b status ahead ahead 14 behind 0`, die Merges liegen also nach den Releases. App Store, abgefragt am 2026-12-23: neueste Version für 33.0.12 ist `21.0.17@2026-12-04T22:23`, für 34.0.7 `22.0.8@2026-12-04T21:58`, für 35.0.4 `23.0.3@2026-12-04T21:54`.

**Sicherheit der Aussage:** aus Quelltext belegt (Tags, Zweigstände und master wie oben); Merge- und Release-Daten aus der GitHub-API und dem App Store am 2026-12-23. Nicht geprüft: wann 21.0.18, 22.0.9 und 23.0.4 erscheinen.

## Frage 3: Wo sendet der Server das Ereignis, und ist das ein Fehler in groupfolders?

**Befund.** In allen geprüften Server-Versionen (33.0.12, 34.0.3, 34.0.7, 35.0.4, master) senden nur `Trashbin::restore` beziehungsweise auf master der Dienst `Trashbin` die Ereignisse. Weder `TrashManager` noch die Sabre-Schicht (`AbstractTrash`, `RestoreFolder`, `TrashbinPlugin`) senden etwas; ein fremdes `ITrashBackend` bekommt das Ereignis also nicht geschenkt. Eine dokumentierte Erwartung, dass ein Backend das Ereignis selbst sendet, gibt es nicht: die Schnittstelle sagt zu `restoreItem` nur „Restore a trashbin item“, und der PR, der das Ereignis einführte (#41765, gemergt 2023-11-30, `@since 28.0.0`), nennt nur `Trashbin.php` als Sender. Es ist also eine Lücke im Vertrag zwischen Server und Backends; die groupfolders-Betreuer haben sie als Fehler in groupfolders angenommen und dort behoben („fix(trash)“, „fixes: #5218“).

**Belege.**

Sender je Version (eigene Suche über `apps/` und `lib/` der Klone, ohne Tests): v33.0.12 `apps/files_trashbin/lib/Trashbin.php:577` und `597`, v34.0.3 und v34.0.7 `:583` und `607`, v35.0.4 `:581` und `605`; master `apps/files_trashbin/lib/Trashbin.php:453` und `481`:
```php
		$event = new BeforeNodeRestoredEvent($sourceNode, $targetNode, $run);
```
```php
		$this->eventDispatcher->dispatchTyped(new NodeRestoredEvent($restoredFrom, $targetNode));
```

Kein zentraler Versand, alle Versionen: `TrashManager::restoreItem` reicht nur weiter (v33.0.12 `:67-68`, v34.0.3 `:71-72`, v35.0.4 `:72-73`, master `:51-52`); master:
```php
	public function restoreItem(ITrashItem $item) {
		return $item->getTrashBackend()->restoreItem($item);
```
In `TrashManager.php` und `lib/Sabre/*.php` kommt in keiner Version `dispatch` oder `emitHook` vor.

Schnittstelle, server v34.0.3, `apps/files_trashbin/lib/Trash/ITrashBackend.php:37-43` (in 33.0.12, 35.0.4 und master wortgleich):
```php
	/**
	 * Restore a trashbin item
	 *
	 * @param ITrashItem $item
	 * @since 15.0.0
	 */
	public function restoreItem(ITrashItem $item);
```

Ereignisklasse, server v34.0.3, `apps/files_trashbin/lib/Events/NodeRestoredEvent.php`:
```php
/**
 * @since 28.0.0
 */
class NodeRestoredEvent extends AbstractNodesEvent {
```

PR #41765 („Synchronize operation on live photo files“), Beschreibung:
```
- I create a `BeforeNodeRestoredEvent` event to react to restore action from the trashbin
- I created `NodeRestoredEvent`, for completeness.
- Both are emitted from `apps/files_trashbin/lib/Trashbin.php`
```

**Sicherheit der Aussage:** aus Quelltext belegt für Server 33.0.12, 34.0.3, 34.0.7, 35.0.4 und master. Das Handbuch für Entwickler beschreibt die Ereignisse von files_trashbin nur in den Release-Notes zu 36 (Frage 4); eine Vorgabe an Backends steht dort nicht (Volltextsuche in nextcloud/documentation nach `NodeRestoredEvent`: zwei Treffer, `admin_manual/webhook_listeners/index.rst` und `developer_manual/release_notes/critical_changes.rst`; die erste Datei habe ich nicht gelesen).

## Frage 4: Ist `post_restore` abgekündigt, und wo steht das?

**Befund.** Abgekündigt ist in 33 bis 35 nur der Hook-Mechanismus als Ganzes, per Annotation an `\OCP\Util::connectHook` und `\OCP\Util::emitHook` (`@deprecated 21.0.0`, Ersatz `IEventDispatcher::addListener` beziehungsweise `dispatchTypedEvent`). `OC_Hook` selbst trägt keine Annotation. Der einzelne Hook `post_restore` ist in 33 bis 35 nirgends eigens als abgekündigt markiert. Für Nextcloud 36 führt das Entwicklerhandbuch ihn als **entfernt** mit dem Ersatz `NodeRestoredEvent`; dort steht zugleich, Hooks seien „in Nextcloud 17“ abgekündigt worden, was der Annotation (21.0.0) widerspricht. Der Mechanismus besteht auf master weiter, aber `OC_Hook::connect` lässt nur noch eine Liste erlaubter Signale zu und wirft für alle anderen, darunter `post_restore`, eine `RuntimeException`.

**Belege.**

server v34.0.3, `lib/public/Util.php:403-406` und `418-421` (v33.0.12 `:424-427` und `439-442`, v35.0.4 `:408-411` und `423-426`, master `:437-440` und `452-455`, jeweils gleich):
```php
	 * @since 4.0.0
	 * @deprecated 21.0.0 use \OCP\EventDispatcher\IEventDispatcher::addListener
	 */
	public static function connectHook($signalClass, $signalName, $slotClass, $slotName) {
```
```php
	 * @since 4.0.0
	 * @deprecated 21.0.0 use \OCP\EventDispatcher\IEventDispatcher::dispatchTypedEvent
	 */
	public static function emitHook($signalclass, $signalname, $params = []) {
```

server master, `lib/private/legacy/OC_Hook.php:21` und `81-82` (die Erlaubnisliste enthält kein Trashbin-Signal mehr):
```php
	private static array $allowList = [
```
```php
		if (!$found) {
			throw new \RuntimeException("The signal $signalClass::$signalName is no longer emitted in server. Listening to it is NOOP.");
```
Die Prüfung kam mit Commit e08c75a165 („feat: Throw an error when trying to listen to no longer used signals“, 2026-09-17); die Einträge `[Trashbin::class,'post_moveToTrash']` und `[Trashbin::class,'post_restore']` entfernte Commit 2d1b68d1f0 im PR #67421 (gemergt 2026-12-14). v33.0.12, v34.0.3, v34.0.7 und v35.0.4 haben keine Erlaubnisliste (`allowList` kommt in `OC_Hook.php` dieser Tags nicht vor).

Commit 2d1b68d1f0 (server, Carl Schwan), Nachricht:
```
feat(files_trashbin)!: replace the legacy trash bin hooks with a typed event

Nothing in the Nextcloud organization listens to post_moveToTrash or
post_restore anymore, and the OCP\Trashbin hooks stopped being emitted
earlier while still being allowed, so listeners failed silently.
NodeMovedToTrashEvent joins NodeRestoredEvent as the typed replacement.
```

nextcloud/documentation master 574563da, `developer_manual/release_notes/critical_changes.rst:217-224` und `304-305`:
```rst
Removed legacy hooks
^^^^^^^^^^^^^^^^^^^^

Hooks were the predecessor of the current Nextcloud event system.
They were deprecated in Nextcloud 17 in favor of the event system in general
and specific hooks based on when a replacement event was available.
With Nextcloud 36 the following hooks were removed,
if your app relies on them please migrate to the replacement event.
```
```rst
   * - ``\OCA\Files_Trashbin\Trashbin::post_restore``
     - ``OCA\Files_Trashbin\Events\NodeRestoredEvent``
```

Zwei Eigenschaften von `OC_Hook` in 33 bis 35, die einen Listener betreffen (server v34.0.3, `lib/private/legacy/OC_Hook.php:71-100`): der Signalname wird byteweise verglichen, ohne den führenden Backslash zu entfernen (das tut erst master), und eine Ausnahme im Listener wird geloggt und verschluckt, außer `HintException` und `ServerNotAvailableException`:
```php
			} catch (Throwable $e) {
				// a failing hook handler must not break the operation that emitted
				// the signal, this includes Errors like TypeError
```

**Sicherheit der Aussage:** aus Quelltext und Handbuch belegt (Stände wie oben).

## Frage 5: Gibt es das Thema upstream schon?

**Befund.** Ja. Genau dieser Fehler ist als groupfolders #5218 gemeldet (2026-11-06, Nextcloud 35.0.2 mit groupfolders 23.0.1, ausdrücklich mit „full text search“ als Folge) und mit PR #5287 samt drei Backports behoben. Ein neuer Fehlerbericht wäre ein Duplikat.

Gesucht am 2026-12-23 über `gh api search/issues` mit `repo:nextcloud/groupfolders` und `repo:nextcloud/server` und je diesen Begriffen: `NodeRestoredEvent`, `"restore event"`, `post_restore`, `trashbin restore event`, `restore search index`, `fulltextsearch restore`, `restored trash event`. Dazu in den Verbraucher-Apps (Frage 6): `repo:nextcloud/files_fulltextsearch restore`, `repo:nextcloud/files_fulltextsearch groupfolders trash`, `repo:nextcloud/fulltextsearch restore trash`, `repo:nextcloud/context_chat restore`, `repo:nextcloud/context_chat groupfolders trash`, `repo:nextcloud/activity restore groupfolder`, `repo:nextcloud/activity restored team folder`. Rohantworten: `api/search_*.json`.

| Repo | Nummer | Art | Zustand | Datum | Inhalt |
|---|---|---|---|---|---|
| groupfolders | #5218 | Issue | geschlossen (completed) | 2026-11-06 bis 2026-12-07 | „Restore from the team folder trash dispatches no NodeRestoredEvent“: genau unser Befund, Ursache und Abhilfe beschrieben. |
| groupfolders | #5287 | PR | gemergt 2026-12-07 | 2026-11-25 | Sendet `NodeRestoredEvent` und `BeforeNodeRestoredEvent` in `restoreItem`, Hook bleibt; Backport auf stable33 bis 35 vom Betreuer freigegeben. |
| groupfolders | #5325 / #5326 / #5327 | PR | gemergt 2026-12-10 | 2026-12-07 | Backports von #5287 nach stable33, stable34, stable35. |
| groupfolders | #5364 | PR | gemergt 2026-12-21 | | Laut GitHub-API der PR, über den Commit 1cb11ef2dc (Hook auf master entfernt) einging; Titel „test: Update PHPUnit to 11.5“. |
| groupfolders | #2641 | PR | gemergt 2023-12-21 | | „Emit hook for restore“, führte den Hook in `restoreItem` ein, damit die Activity-App Wiederherstellungen zeigt. |
| groupfolders | #442 | Issue | offen | seit 2019-05-22 | Das Backend sende die Papierkorb-Signale nicht; ein Kommentar von 2024-09-09 sagt, die Hälfte zur Wiederherstellung sei mit #2641 erledigt. |
| server | #67421 | PR | gemergt 2026-12-14 | 2026-12-02 | Portiert den Papierkorb auf die Node-API, entfernt die Trashbin-Hooks für 36, Wiederherstellen sendet zusätzlich `NodeRenamedEvent`. |
| server | #41765 | PR | gemergt 2023-11-30 | | Führte `BeforeNodeRestoredEvent` und `NodeRestoredEvent` ein, Sender nur `Trashbin.php`. |
| server | #53752 / #54526 | PR | gemergt 2025-08-19 / geschlossen 2026-12-01 | | „fix: fix trashbin restore events“ (richtiger Basisordner für den Zielknoten) und sein stable31-Backport. |
| server | #37194 | Issue | offen | seit 2023-03-13 | „Create typed events for all remaining hooks used by admin_audit“, nennt `post_restore`. |
| files_fulltextsearch | #346 | Issue | offen | seit 2025-12-08 | Wiederhergestellte Dateien werden nicht neu indexiert, unabhängig von Team Folders. |
| files_fulltextsearch | #472 | Issue | geschlossen als Duplikat von #346 | 2026-11-06 bis 2026-12-09 | Gleicher Befund, Ursache: kein Listener auf `NodeRestoredEvent`. |
| files_fulltextsearch | #587 | PR | offen | seit 2026-12-20 | Fügt einen Listener auf `NodeRestoredEvent` hinzu. |
| files_fulltextsearch | #69 | Issue | geschlossen 2023-10-02 | seit 2019-06-07 | „Fulltextsearch live fail to index files that are restored from trashbin“. |

Weitere Treffer der Suchen betreffen andere Themen (Kalender-Papierkorb, Rechte beim Wiederherstellen wie groupfolders #5348, #4830, #3339, Abhängigkeits-Updates) und tragen nichts zu dieser Frage bei. In nextcloud/activity und nextcloud/context_chat: nichts gefunden zu wiederhergestellten Team-Folder-Dateien (Begriffe und Datum wie oben).

**Sicherheit der Aussage:** aus den Trackern belegt (GitHub-API, 2026-12-23). Die Suche ist eine Stichwortsuche; ein Eintrag mit ganz anderen Wörtern kann fehlen.

## Frage 6: Trifft es nachweislich auch andere Apps?

**Befund.** Die Aussage „trifft jede indexierende App“ ist **nicht belegt und für die geprüften Apps größtenteils falsch**. Betroffen ist nach dem Quelltext nur, wer ausschließlich auf `NodeRestoredEvent` hört. Das sind Findling (gemessen) und files_fulltextsearch erst dann, wenn PR #587 gemergt ist. Activity und admin_audit hören in 33 bis 35 auf den Hook und sehen Team-Folder-Wiederherstellungen deshalb nach dem Quelltext; auf master hören beide auf `NodeRestoredEvent`, das groupfolders master sendet. files_versions hört auf keins von beiden. files_fulltextsearch verpasst Wiederherstellungen ganz allgemein (eigener Fehler #346), nicht wegen groupfolders. context_chat hört auf `CacheEntryInsertedEvent`, nicht auf das Ereignis; ob es Team-Folder-Wiederherstellungen sieht, hängt am Cache-Zweig und ist offen.

**Belege.**

nextcloud/activity stable34 17ad706d, `lib/AppInfo/Application.php:66`, `144`, `180` (stable33 0a656d91 und stable35 1fe15a82 zeilengleich; Aufruf liegt in `register()`, `boot()` beginnt in Zeile 148); `appinfo/info.xml:24-25` Typ `filesystem`:
```php
	public function register(IRegistrationContext $context): void {
```
```php
		$this->registerFilesActivity($context);
```
```php
		Util::connectHook('\OCA\Files_Trashbin\Trashbin', 'post_restore', FilesHooksStatic::class, 'fileRestore');
```
activity master a1181773, `lib/AppInfo/Application.php:182`:
```php
		$context->registerEventListener(NodeRestoredEvent::class, NodeRestoredListener::class);
```

server v34.0.3, `apps/admin_audit/lib/AppInfo/Application.php:232` (aus `boot()` über `registerLegacyHooks`, Zeile 145 und 156), `apps/admin_audit/appinfo/info.xml:17-18` Typ `logging`, `apps/admin_audit/lib/Actions/Trashbin.php`:
```php
		Util::connectHook('\OCA\Files_Trashbin\Trashbin', 'post_restore', $trashActions, 'restore');
```
```php
		$this->log('File "%s" restored from trash bin.',
			['path' => $params['filePath']], ['path']
```
server master, `apps/admin_audit/lib/AppInfo/Application.php:167`:
```php
		$context->registerEventListener(NodeRestoredEvent::class, TrashbinEventListener::class);
```

files_versions: in `apps/files_versions/lib` von v34.0.3, v35.0.4 und master kein Vorkommen von `post_restore`, `NodeRestoredEvent` oder `Files_Trashbin\Trashbin` (eigene Suche); der gewöhnliche Papierkorb stellt Versionen selbst zurück (`Trashbin.php:611`, `self::restoreVersions(...)`).

nextcloud/files_fulltextsearch v34.0.3 53aa1042, `lib/AppInfo/Application.php:56-63` (v33.0.2, v35.0.2 und master ebenso ohne Restore-Listener):
```php
		$context->registerEventListener(NodeCreatedEvent::class, FileCreated::class);
		$context->registerEventListener(NodeWrittenEvent::class, FileChanged::class);
		$context->registerEventListener(NodeRenamedEvent::class, FileRenamed::class);
		$context->registerEventListener(NodeDeletedEvent::class, FileDeleted::class);

		$context->registerEventListener(CacheEntryInsertedEvent::class, FileCacheChanged::class);
		$context->registerEventListener(CacheEntryUpdatedEvent::class, FileCacheChanged::class);
		$context->registerEventListener(CacheEntryRemovedEvent::class, FileCacheChanged::class);
```
`lib/Listeners/FileCacheChanged.php:34` und `51` (Heimspeicher und Ordner werden übergangen; Team Folders sind kein Heimspeicher):
```php
		if ($storage->instanceOfStorage(IHomeStorage::class) || str_starts_with($event->getPath(), 'appdata_')) {
```
```php
				if ($entry === false || $entry->getMimeType() === FileInfo::MIMETYPE_FOLDER) {
```

nextcloud/context_chat v5.6.0 b8383e48 (`<nextcloud min-version="32" max-version="36"/>`), `lib/AppInfo/Application.php:67-72`, kein `NodeRestoredEvent`, kein `post_restore`:
```php
		$context->registerEventListener(BeforeNodeDeletedEvent::class, FileListener::class);
		$context->registerEventListener(NodeCreatedEvent::class, FileListener::class);
		$context->registerEventListener(CacheEntryInsertedEvent::class, FileListener::class);
		$context->registerEventListener(NodeRenamedEvent::class, FileListener::class);
		$context->registerEventListener(NodeRemovedFromCache::class, FileListener::class);
		$context->registerEventListener(NodeWrittenEvent::class, FileListener::class);
```

Tracker: nur groupfolders #5218 nennt die Volltextsuche als betroffen; die files_fulltextsearch-Meldungen #346 und #472 betreffen Wiederherstellung allgemein. Keine Meldung in activity oder context_chat (Frage 5).

**Sicherheit der Aussage:** aus Quelltext belegt, welche App worauf hört (Stände wie oben). Nicht geprüft: ob files_fulltextsearch und context_chat eine Team-Folder-Wiederherstellung über die Cache-Ereignisse tatsächlich erfassen.

## Frage 7: Was fehlt für einen nachvollziehbaren Bericht?

**Befund.** Für groupfolders fehlt nichts mehr: #5218 beschreibt den Fehler, #5287 enthält Tests dafür (`tests/Trash/TrashBackendTest.php` +58 und +79 Zeilen laut Commit-Liste), und die Behebung liegt auf allen drei Stable-Zweigen. Ein neuer Bericht (RUECK-03) wäre ein Duplikat. Was bleibt, ist eine eigene Messung, die D-19 ohnehin verlangt und die belegt, was eine Instanz heute und nach dem nächsten Release sieht. Sie ist Vorbedingung für jeden Text nach außen: erst messen, dann entwerfen, und nach dem Stand von heute ist der Entwurf eines Fehlerberichts nicht mehr nötig.

Kleinste Wiederholung ohne Findling (nicht ausgeführt):

1. Nextcloud 34.0.7 mit groupfolders 22.0.8, Apps `admin_audit` und `activity` an, dazu eine Test-App von wenigen Zeilen, die in `register()` per `registerEventListener` auf `OCA\Files_Trashbin\Events\NodeRestoredEvent` hört und eine Logzeile schreibt.
2. Als Mitglied eines Team Folders eine Datei löschen und per WebDAV wiederherstellen: `MOVE /remote.php/dav/trashbin/<uid>/trash/<name>.d<ts>` mit `Destination: /remote.php/dav/trashbin/<uid>/restore/<name>`.
3. Erwartet: die Logzeile der Test-App. Tatsächlich nach dem Quelltext: keine. Positivkontrolle im selben Lauf: `admin_audit` schreibt `File "/<Ordner>/<name>" restored from trash bin.` (der Hook kam an), und dieselbe Probe im eigenen Ordner des Nutzers ergibt beide Zeilen.
4. Gegenprobe mit groupfolders vom Zweig stable34 (df8b7e9a oder neuer) oder 22.0.9, sobald erschienen: jetzt auch die Logzeile der Test-App. Dieselbe Reihe auf 33.0.12/21.0.17 und 35.0.4/23.0.3.

**Sicherheit der Aussage:** Wiederholung aus Quelltext abgeleitet, nicht geprüft. Die Messung kann nur die Ausführung von Phase 48 liefern (D-19, Docker nach D-16).

## Folgen für Phase 48

1. **Der Hook kommt in 33 bis 35 nach dem Quelltext, aber ein Listener in `boot()` hört ihn bei der Wiederherstellung aus der Oberfläche nicht.** `remote.php` lädt nur Apps der Typen `authentication`, `extended_authentication`, `filesystem` und `logging` und die angesprochene App (server v34.0.3, `remote.php:135-137` und `147`); die Companion-App hat kein `<types>` in `php/appinfo/info.xml`, ihr `boot()` läuft dort also nicht (`AppManager::loadApp` ruft `Coordinator::bootApp`, `lib/private/App/AppManager.php:497`). `register()` dagegen läuft in jeder Anfrage für jede aktive App (`lib/base.php:750`, `Coordinator::runInitialRegistration`, `Coordinator.php:48-55`); so meldet activity den Hook an. Der PR-Text von #5287 sagt dasselbe aus Sicht der Betreuer. Gemessen hat es niemand; ein Hook-Listener darf deshalb nur in `register()` stehen, und das muss die Probe am WebDAV-Weg belegen, nicht über `occ trashbin:restore` (die Konsole lädt alle Apps).
2. **Mit dem nächsten groupfolders-Release erledigt sich der Fehler für Findling ohne neuen Code.** Die Companion-App hört schon auf `NodeRestoredEvent` (`php/lib/AppInfo/Application.php:85`) und reiht über `queueRestore($event->getTarget())` ein (`php/lib/Listener/FileEventListener.php:138` und `147`). Ab 21.0.18, 22.0.9 und 23.0.4 (sofern sie die Stable-Zweige ausliefern) kommen Hook und Ereignis wie im gewöhnlichen Papierkorb, ein Hook-Listener würde dann doppelt auslösen (D-03 bleibt zu messen). Das Ziel von groupfolders kann bei misslungener Suche ein `NonExistingFile` oder `NonExistingFolder` sein (master `TrashBackend.php:234-237`); `queueRestore` muss das vertragen.
3. **Auf Nextcloud 36 wäre der Hook-Listener schädlich.** `connectHook` auf `post_restore` wirft auf master eine `RuntimeException`; in `register()` fängt der Coordinator sie, bricht aber den Rest von `register()` der App ab (server master `Coordinator.php:109` und `112`). Heute unterstützt die Companion-App nur 33 bis 35 (`<nextcloud min-version="33" max-version="35"/>`), der Listener bräuchte trotzdem eine Sperre, bevor 36 dazukommt.
4. **Was den Zuschnitt ändert.** Zur Wahl stehen nach dieser Prüfung zwei Wege, die der Owner entscheiden sollte: (A) eine Brücke für Instanzen mit groupfolders bis 21.0.17, 22.0.8 und 23.0.3: Hook-Listener in `register()`, Pfad aus `filePath` relativ zum Dateiordner des Session-Nutzers über die Dateischicht auflösen (D-06), gegen NC 36 abgesichert, doppelte Auslösung gemessen; (B) kein Hook-Listener, sondern die Probe gegen die kommenden groupfolders-Versionen, dazu Doku in docs/reconcile.md mit der Mindestversion und der nächtlichen Selbstheilung als Rückfall. In beiden Wegen bleibt die Probe aus D-08 bis D-10 nötig, und für (B) braucht die CI-Strecke groupfolders vom Stable-Zweig, solange es kein Release gibt (ob die App aus dem Git-Stand ohne gebautes Frontend für einen reinen WebDAV-Test aktivierbar ist, ist nicht geprüft). RUECK-03 (Phase 49) entfällt als Fehlerbericht; die Haltebedingung aus D-20 greift.

## Urteil

(1) Aus Quelltext belegt: Es ist ein Fehler in groupfolders, von den Betreuern als solcher angenommen (#5218 geschlossen, PR #5287), weil `TrashBackend::restoreItem()` in 21.0.17, 22.0.8 und 23.0.3 nur den abgekündigten Hook `post_restore` sendet und kein `NodeRestoredEvent`, während der Server das Ereignis nur in `Trashbin::restore` sendet und von Backends nichts verlangt; behoben auf master (seit 2026-12-07, dort ohne Hook) und auf stable33, stable34, stable35 (seit 2026-12-10, mit Hook), noch in keinem Release; auf Nextcloud 36 (master) ist der Hook entfernt und `connectHook` darauf wirft.
(2) Von uns gemessen: mit groupfolders 22.0.8 auf Nextcloud 34.0.3 am 2026-12-10 bleibt eine im Team Folder wiederhergestellte Datei bis zum nächtlichen Abgleich unauffindbar; welches Signal ankommt, wurde dabei nicht gemessen, nur am Quelltext abgelesen.
(3) Nicht geprüft: ob ein Listener auf den Hook bei einer Wiederherstellung über WebDAV aufgerufen wird (in `register()` gegenüber `boot()`), welches `CacheEntry*Event` auf dem Team-Folder-Weg fällt, das Verhalten auf 33.0.12/21.0.17 und 35.0.4/23.0.3, das Ereignis mit den Stable-Ständen, und wann 21.0.18, 22.0.9 und 23.0.4 erscheinen.
