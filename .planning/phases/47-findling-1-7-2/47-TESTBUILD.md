# Testbuild 1.7.2-rc.1 (Plan 47-12, REL-09)

Testbuild für den Melder von #64 nach Muster 43-10: kein öffentliches Pre-Release, signiertes Companion-Archiv als CI-Artefakt, unveränderliches Backend-Image per Commit-Tag, Versionsnachweis über rc-version-proof.yml (1.7.2 > 1.7.2-rc.1 > 1.7.1 auf Server und AppAPI). Jeder Push und Dispatch nur mit eigener Freigabezeile in 47-FREIGABEN.md (B2).

## Kandidat

- audited_head: c319ac70b6ec4a48f7a95d866cfe7c5346ea7ba4 (47-AUDIT.md, kein offener Befund)
- ci_head: 18632d39463b10dcf1627c0a38a8d52fb9da817b (status_47_11: passed; alle Workflows grün, shared-storage-64 inkl. Positivkontrolle an v1.7.1)
- Branch rc/1.7.2-rc.1: lokaler Kopf f40bb6d0, aufgesetzt auf ci_head. Der Branch wird NIE nach main gemergt (T-47-29).
- Diff rc gegen ci_head: genau drei Versionszeilen (php/appinfo/info.xml version; backend/appinfo/info.xml version und image-tag, alle auf 1.7.2-rc.1) plus testbuild/1.7.2-rc.1/info.xml (version 1.7.2-rc.1, image-tag Platzhalter bis zum Image-Nachweis).
- Diff rc gegen audited_head außerhalb .planning: zusätzlich nur der Testaufbau aus 47-11 (setup-test-nc, shared-storage-64, test_shared_storage_steps.py); Produktcode byte-gleich (git diff c319ac70..rc über backend/src, php/lib, php/templates, php/src leer).
- Proof-Anpassung auf main (lokal, Push braucht Freigabe in Task 2): Commit be216fd3, scripts/ci/rc_version_proof.sh. Inhalt: BASE_VERSION 1.7.1, STORE_VERSION 1.7.2, Melder-Pfad testbuild/\<version\>/info.xml, A6 prüft statt 1.6.3-Migration/Hint-Flag die E-47-12-Zusicherung (keine neue findling-Migration seit 1.7.1, oc_migrations-Vergleich vor/nach dem Upgrade), A5 baut die Store-förmige info.xml auch aus einem Checkout, der noch 1.7.1 trägt (version und image-tag per sed). Die Workflow-Datei rc-version-proof.yml ist unverändert; ihre Defaults (1.6.3-rc.1) werden beim Dispatch überschrieben.
- Geplante Proof-Eingaben (Task 6): rc_version=1.7.2-rc.1, rc_ref=rc/1.7.2-rc.1, archive_run_id=AUSSTEHEND (Task 5), image_sha=AUSSTEHEND (Task 3), from_rc_ref und from_archive_run_id leer (der Melder läuft auf dem Release 1.7.1, nicht auf einem früheren Kandidaten).

## Proof

AUSSTEHEND (Task 6): Lauf-ID rc-version-proof.yml, Ergebnis je Job (a6-companion stable33/stable34, a5-backend), wörtliche Vergleichsausgaben (php -r version_compare: 1.7.2 > 1.7.2-rc.1 > 1.7.1 auf Server und AppAPI), Store-Erkennung AppAPI (Datei:Zeile), HaRP-Weg app_api:app:update --info-xml landet bei 1.7.2-rc.1, E-47-12-Zeile (oc_migrations unverändert).

## Artefakte

AUSSTEHEND:
- release.yml-Dispatch (create_release=false) auf rc/1.7.2-rc.1 (Task 5): Lauf-ID, Artefakt store-release, findling.tar.gz Größe und SHA-256, Signaturprüfung "Verified OK", Aufbewahrung und Ablaufdatum.
- Image (Task 3): docker.yml-Lauf des rc-Pushs, unveränderlicher Tag ghcr.io/street1983nk/findling_backend:\<sha\> (\<sha\> = Kopf des rc-Pushs), Digest für amd64 und arm64.
- Raw-URL der Test-info.xml (Task 4, nach Einsetzen des image-tag): https://raw.githubusercontent.com/street1983nk/nextcloud-search/rc/1.7.2-rc.1/testbuild/1.7.2-rc.1/info.xml

## Anleitung für den Melder

Entwurf (englisch, wird mit den echten Werten aus den Tasks 3 bis 6 vervollständigt; der Kommentar in #64 entsteht erst in 47-13 mit eigener Owner-Freigabe, E-47-06):

> Hi, here is a test build 1.7.2-rc.1 with the fix for this issue, if you would like to try it before the store release.
>
> **Backend (External Apps):**
>
> ```
> occ app_api:app:update findling_backend --info-xml https://raw.githubusercontent.com/street1983nk/nextcloud-search/rc/1.7.2-rc.1/testbuild/1.7.2-rc.1/info.xml
> ```
>
> If the update is refused because the version is not newer, repeat the same command with `--force-update`. This pulls the immutable image `ghcr.io/street1983nk/findling_backend:IMAGE_SHA_AUSSTEHEND` (built by CI from the exact commit of this test build).
>
> **Companion app (PHP):**
>
> Download `findling.tar.gz` (attached below, SHA-256 `SHA256_AUSSTEHEND`, signed with the same store key as every release). Then replace the app and upgrade:
>
> ```
> tar -xzf findling.tar.gz -C /path/to/nextcloud/apps/   # replaces apps/findling
> occ upgrade
> ```
>
> `occ app:list` should now show `findling 1.7.2-rc.1` and `occ app_api:app:list` the backend at `1.7.2-rc.1`. There is no new database migration in this update.
>
> **What to expect after the update:** files that 1.7.1 wrongly removed from the search index are re-extracted exactly once, throttled like a normal reconcile round, and files that ended up as repeatedly stuck are offered one more time. After that the instance should be quiet again, with no foreign deletion jobs in the queue. The store release 1.7.2 will later appear as a regular update over this test build.
>
> **Back to 1.7.1 (if you want to roll back):** install the released companion 1.7.1 over `apps/findling` (archive from the GitHub release v1.7.1, or from the app store) and run `occ upgrade`; for the backend run:
>
> ```
> occ app_api:app:update findling_backend --info-xml https://raw.githubusercontent.com/street1983nk/nextcloud-search/v1.7.1/backend/appinfo/info.xml --force-update
> ```
>
> (`--force-update` is needed because a downgrade is not a newer version.)

Prüfung der Anleitung: keine internen Pfade, keine IPs, keine Namen außer dem öffentlichen Repo; `/path/to/nextcloud` ist ein neutraler Platzhalter.
