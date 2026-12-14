# Antworten Phase 47 (Plan 47-13)

Verlauf von #64 vollständig gelesen (03.12.2026, Scratchpad issue64.txt): Owner hat dem Melder einen Testbuild zugesagt, Melder (hverlin) hat die Indexierung pausiert und testet gern. Sprache des Issues: Englisch. Kein Kommentar ohne Zeile `Freigabe Kommentar 64 47-13` (B2, B7); E-47-06 und E-47-07 sind eigene Entscheide davor.

## Entwurf Kommentar 64

> Hi, the test build 1.7.2-rc.1 with the fix is ready, if you would like to try it before the store release.
>
> What it changes: the missing check and the reconcile bookmark now carry the root of the mount, so Team Folders that share one storage no longer mark each other's files as deleted. Files that 1.7.1 wrongly removed from the index are re-extracted once, throttled like a normal reconcile round, and files that ended up as repeatedly stuck are offered one more time. There is no new database migration in this update, and the store release 1.7.2 will later install as a regular update over this test build.
>
> **Backend (External Apps):**
>
> ```
> occ app_api:app:update findling_backend --info-xml https://raw.githubusercontent.com/street1983nk/nextcloud-search/rc/1.7.2-rc.1/testbuild/1.7.2-rc.1/info.xml
> ```
>
> If the update is refused because the version is not newer, repeat the same command with `--force-update`. This pulls the immutable image `ghcr.io/street1983nk/findling_backend:f40bb6d0614a6f6468b10291cee965751aa23f79` (built by CI from the exact commit of this test build, amd64 and arm64).
>
> **Companion app (PHP):**
>
> Download `findling.tar.gz` from the CI artifact of this build (run 47039962926, artifact `store-release`; SHA-256 `155419ac0b66ddb0b048cb89ead7bcb62b651fbc45a7121d75c6b90cd54e375e`, signed with the same store key as every release), then:
>
> ```
> tar -xzf findling.tar.gz -C /path/to/nextcloud/apps/   # replaces apps/findling
> occ upgrade
> ```
>
> `occ app:list` should then show `findling 1.7.2-rc.1` and `occ app_api:app:list` the backend at `1.7.2-rc.1`. After you resume indexing, the instance should settle down again with no foreign deletion jobs in the queue.
>
> If you find the time, these numbers before and a day after the update would help me confirm the fix on your real topology (the Findling admin settings page shows the counters of both halves; `occ findling:index --status` prints the queue and the end states):
>
> - documents in the index and tombstones
> - open deletion jobs in the queue
> - files counted as failed (repeatedly stuck)
> - roughly how the backend memory (RSS) behaves after the update
>
> **Back to 1.7.1 (if you want to roll back):** install the released companion 1.7.1 over `apps/findling` (archive from the GitHub release v1.7.1 or the app store) and run `occ upgrade`; for the backend:
>
> ```
> occ app_api:app:update findling_backend --info-xml https://raw.githubusercontent.com/street1983nk/nextcloud-search/v1.7.1/backend/appinfo/info.xml --force-update
> ```
>
> Thanks again for the precise report and for pausing the indexing.

## Variante ohne Rückfrage

Wie oben, aber ohne den Absatz "If you find the time ..." samt der vier Listenpunkte.

Prüfung: keine At-Erwähnung, keine closes/fixes/resolves-Wörter, keine internen Pfade oder IPs, keine Gedankenstriche, keine Emojis; Download-Hinweis nennt nur den öffentlichen CI-Lauf.

## Freigabetext Kommentar 64

Wortgleich mit dem Entwurf oben (Owner "Ok" = Option a, mit Rückfrage, keine Textwünsche):

> Hi, the test build 1.7.2-rc.1 with the fix is ready, if you would like to try it before the store release.
>
> What it changes: the missing check and the reconcile bookmark now carry the root of the mount, so Team Folders that share one storage no longer mark each other's files as deleted. Files that 1.7.1 wrongly removed from the index are re-extracted once, throttled like a normal reconcile round, and files that ended up as repeatedly stuck are offered one more time. There is no new database migration in this update, and the store release 1.7.2 will later install as a regular update over this test build.
>
> **Backend (External Apps):**
>
> ```
> occ app_api:app:update findling_backend --info-xml https://raw.githubusercontent.com/street1983nk/nextcloud-search/rc/1.7.2-rc.1/testbuild/1.7.2-rc.1/info.xml
> ```
>
> If the update is refused because the version is not newer, repeat the same command with `--force-update`. This pulls the immutable image `ghcr.io/street1983nk/findling_backend:f40bb6d0614a6f6468b10291cee965751aa23f79` (built by CI from the exact commit of this test build, amd64 and arm64).
>
> **Companion app (PHP):**
>
> Download `findling.tar.gz` from the CI artifact of this build (run 47039962926, artifact `store-release`; SHA-256 `155419ac0b66ddb0b048cb89ead7bcb62b651fbc45a7121d75c6b90cd54e375e`, signed with the same store key as every release), then:
>
> ```
> tar -xzf findling.tar.gz -C /path/to/nextcloud/apps/   # replaces apps/findling
> occ upgrade
> ```
>
> `occ app:list` should then show `findling 1.7.2-rc.1` and `occ app_api:app:list` the backend at `1.7.2-rc.1`. After you resume indexing, the instance should settle down again with no foreign deletion jobs in the queue.
>
> If you find the time, these numbers before and a day after the update would help me confirm the fix on your real topology (the Findling admin settings page shows the counters of both halves; `occ findling:index --status` prints the queue and the end states):
>
> - documents in the index and tombstones
> - open deletion jobs in the queue
> - files counted as failed (repeatedly stuck)
> - roughly how the backend memory (RSS) behaves after the update
>
> **Back to 1.7.1 (if you want to roll back):** install the released companion 1.7.1 over `apps/findling` (archive from the GitHub release v1.7.1 or the app store) and run `occ upgrade`; for the backend:
>
> ```
> occ app_api:app:update findling_backend --info-xml https://raw.githubusercontent.com/street1983nk/nextcloud-search/v1.7.1/backend/appinfo/info.xml --force-update
> ```
>
> Thanks again for the precise report and for pausing the indexing.

## Gepostet

- URL: https://github.com/street1983nk/nextcloud-search/issues/64#issuecomment-7374678014
- Zeit: 2026-12-03 10:04 UTC, Freigabezeile "Freigabe Kommentar 64 47-13" unmittelbar davor in 47-FREIGABEN.md
- Wortgleichheit belegt: gh api repos/.../issues/comments/7374678014 (.body) gegen die Postdatei verglichen, Ergebnis WORTGLEICH (Scratchpad comment64.md / comment64_posted.md)

## Melder-Tor 47-16

Entscheid Melder-Tor 47-16: Der Melder hverlin hat auf den Testbuild-Kommentar vom
03.12.2026 (issuecomment-7374678014) bis zum 09.12.2026 nicht geantwortet, also sechs
Tage. Seine einzige Aeusserung im Issue ist vom 29.11.2026 und steht vor dem Testbuild.
Die Bitte um Zahlen war unverbindlich formuliert ("if you find the time"), er schuldet
also keine Rueckmeldung, und ein Warten auf ihn hat kein natuerliches Ende.
Dem Owner wurde dieser Stand am 09.12.2026 vorgelegt, mit beiden Wegen zur Auswahl
(ohne Rueckmeldung freigeben oder weiter warten). Entscheid: Owner-Freigabe.

## Gepostet Abschluss 64

Der Plan 47-23 sah diesen Kommentar für sich vor, mit dem Issue offen bleibend (Owner-Entscheid vom 27.11.: erledigte Issues später schließen). Am 10.12.2026 wies der Owner an, die erledigten Issues zu schließen; der neuere Auftrag geht vor. Der Kommentar wurde deshalb in 47-22 gepostet und das Issue unmittelbar danach geschlossen, beides unter der Zeile „Freigabe Kommentar #64 47-22“.

Gepostet 2026-12-10 10:34 UTC, issuecomment-7583101769. Wortlaut:

```
1.7.2 is in the app store now, both halves (findling and findling_backend).
You can update from the apps page. The test build 1.7.2-rc.1 is superseded,
please use the store version instead.

After the update you can turn indexing back on. An instance that ran into the
loop heals itself: files that 1.7.1 removed by mistake are indexed again, once
per file, throttled like a normal reconcile round. Nothing to configure.

Closing this as fixed. Thanks again for the precise analysis, it made the fix
straightforward.
```

Abgleich gegen den freigegebenen Entwurf: wortgleich bis auf eine zusätzliche Leerzeile am Ende, die GitHub anfügt. Keine @-Erwähnung, kein Pfad, keine Interna. Der Satz zum überholten Testbuild deckt T-47-52.

Nicht enthalten ist die im Plan erwogene Bitte um eine Store-Bewertung. Sie wäre ein zweiter Kommentar an denselben Melder gewesen; ohne eigenen Anlass habe ich darauf verzichtet.
