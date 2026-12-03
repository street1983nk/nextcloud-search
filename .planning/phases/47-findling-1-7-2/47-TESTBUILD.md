# Testbuild 1.7.2-rc.1 (Plan 47-12, REL-09)

Testbuild für den Melder von #64 nach Muster 43-10: kein öffentliches Pre-Release, signiertes Companion-Archiv als CI-Artefakt, unveränderliches Backend-Image per Commit-Tag, Versionsnachweis über rc-version-proof.yml (1.7.2 > 1.7.2-rc.1 > 1.7.1 auf Server und AppAPI). Jeder Push und Dispatch nur mit eigener Freigabezeile in 47-FREIGABEN.md (B2).

## Kandidat

- audited_head: c319ac70b6ec4a48f7a95d866cfe7c5346ea7ba4 (47-AUDIT.md, kein offener Befund)
- ci_head: 18632d39463b10dcf1627c0a38a8d52fb9da817b (status_47_11: passed; alle Workflows grün, shared-storage-64 inkl. Positivkontrolle an v1.7.1)
- Branch rc/1.7.2-rc.1: aufgesetzt auf ci_head mit f40bb6d0, Kopf nach dem image-tag-Commit 7bf92413 (beide gepusht mit eigener Freigabe). Der Branch wird NIE nach main gemergt (T-47-29).
- Diff rc gegen ci_head: genau drei Versionszeilen (php/appinfo/info.xml version; backend/appinfo/info.xml version und image-tag, alle auf 1.7.2-rc.1) plus testbuild/1.7.2-rc.1/info.xml (version 1.7.2-rc.1, image-tag Platzhalter bis zum Image-Nachweis).
- Diff rc gegen audited_head außerhalb .planning: zusätzlich nur der Testaufbau aus 47-11 (setup-test-nc, shared-storage-64, test_shared_storage_steps.py); Produktcode byte-gleich (git diff c319ac70..rc über backend/src, php/lib, php/templates, php/src leer).
- Proof-Anpassung auf main (lokal, Push braucht Freigabe in Task 2): Commit be216fd3, scripts/ci/rc_version_proof.sh. Inhalt: BASE_VERSION 1.7.1, STORE_VERSION 1.7.2, Melder-Pfad testbuild/\<version\>/info.xml, A6 prüft statt 1.6.3-Migration/Hint-Flag die E-47-12-Zusicherung (keine neue findling-Migration seit 1.7.1, oc_migrations-Vergleich vor/nach dem Upgrade), A5 baut die Store-förmige info.xml auch aus einem Checkout, der noch 1.7.1 trägt (version und image-tag per sed). Die Workflow-Datei rc-version-proof.yml ist unverändert; ihre Defaults (1.6.3-rc.1) werden beim Dispatch überschrieben.
- Proof-Eingaben (Task 6, gelaufen): rc_version=1.7.2-rc.1, rc_ref=rc/1.7.2-rc.1, archive_run_id=47039962926, image_sha=f40bb6d0614a6f6468b10291cee965751aa23f79, from_rc_ref und from_archive_run_id leer (der Melder läuft auf dem Release 1.7.1, nicht auf einem früheren Kandidaten).
- rc-Branch-Kopf nach Einsetzen des image-tag: 7bf92413 (gepusht mit Freigabe "Push rc-infoxml 47-12"). Die Branch-Gates auf rc sind erwartbar rot: Store-Release-Wächter akzeptieren nur X.Y.Z (tests/test_store_metadata.py README-Link-Wächter, tests/test_update_in_process_proof.py "carries 0 versions", scripts/ci/update_in_process_proof.sh:172 grep X.Y.Z); der Branch geht nie in den Store und wird nie gemergt, rc-version-proof ist der maßgebliche Nachweis.
- Abweichung: docker.yml wird vom rc-Push nicht ausgelöst (Trigger nur main und v-Tags). Image stattdessen per workflow_dispatch von docker.yml auf dem Ref rc/1.7.2-rc.1 (Freigabe "Dispatch docker-rc 47-12"); der Lauf setzte auch :dev auf diesen Build um (Produktcode identisch zu main), Rücksetzen per Dispatch auf main steht aus (eigene Freigabe).
- Abweichung: das Environment release lässt nur main und v*-Tags zu, der erste release-Dispatch vom rc-Branch wurde abgewiesen (Lauf 47039693460, Job scheitert vor dem ersten Schritt). Mit Owner-Freigabe wurde die Branch-Regel rc/1.7.2-rc.1 (exakt, id 69300184) vorübergehend angelegt und unmittelbar nach dem grünen Lauf wieder entfernt; Beleg: Policy-Liste danach wieder nur main (67637577) und v* (67637578).

## Proof

Lauf rc-version-proof.yml 47045989208 (Dispatch 2026-12-03 05:53 UTC, Freigabe "Dispatch rc-version-proof 47-12"): alle drei Jobs grün.
- a5-backend: php -r version_compare('1.7.2-rc.1','1.7.1','>') = true (raw 1); version_compare('1.7.2','1.7.2-rc.1','>') = true (raw 1). Store-Erkennung AppAPI: apps/app_api/lib/Fetcher/ExAppFetcher.php:124 nutzt version_compare (dazu Update.php:75, AppAPIService.php:412). HaRP-Weg: `occ app_api:app:update findling_backend --info-xml <raw-URL>` lief mit exit 0 ("successfully updated"), `app_api:app:list` zeigt findling_backend 1.7.2-rc.1 [enabled], Logzeile "update to 1.7.2-rc.1 over the raw URL landed, --force-update not needed". Test-info.xml trägt version 1.7.2-rc.1 und image-tag f40bb6d0614a6f6468b10291cee965751aa23f79.
- a6-companion stable33 und stable34: Companion 1.7.1 installiert, rc-Archiv eingespielt (Signatur "Verified OK"), occ upgrade auf 1.7.2-rc.1, Logzeile "oc_migrations for findling unchanged by the upgrade (E-47-12: no new migration since 1.7.1)", Server-Vergleich liest 1.7.2 als neuer als 1.7.2-rc.1.

## Artefakte

- release.yml-Dispatch 47039962926 (create_release=false, Ref rc/1.7.2-rc.1, Kopf 7bf92413): grün. Artefakt store-release (id 15688038462, 55.360.560 B gesamt), läuft ab 2027-01-02. Inhalt: findling.tar.gz 811.803 B, SHA-256 155419ac0b66ddb0b048cb89ead7bcb62b651fbc45a7121d75c6b90cd54e375e, Signatur findling.tar.gz.sig, Prüfung im Lauf "Verified OK"; dazu findling_backend.tar.gz (53.316 B) + .sig und Source-Tarball. Erster Dispatch 47039693460 abgewiesen (Environment, siehe oben).
- Image: docker.yml-Dispatch 47035768278 auf Ref rc/1.7.2-rc.1, grün (Build+Smoke amd64 und arm64, Manifest-Merge). Unveränderlicher Tag ghcr.io/street1983nk/findling_backend:f40bb6d0614a6f6468b10291cee965751aa23f79, Index-Digest sha256:e6bfa10004a85cd707aead04ef27a7eac709ac80f3a9c4ed0b0f059b60119035 (amd64 sha256:56e6529de1f740b24bbb216bf461316940a756a5f510e77601b37bec72c59765, arm64 sha256:45142f7f6146fe67fa463480cd750f07246dc79e34c6195f0e4d1ac55b037cf7; per Registry-API ohne Docker-Daemon gelesen).
- Raw-URL der Test-info.xml: https://raw.githubusercontent.com/street1983nk/nextcloud-search/rc/1.7.2-rc.1/testbuild/1.7.2-rc.1/info.xml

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
> If the update is refused because the version is not newer, repeat the same command with `--force-update`. This pulls the immutable image `ghcr.io/street1983nk/findling_backend:f40bb6d0614a6f6468b10291cee965751aa23f79` (built by CI from the exact commit of this test build).
>
> **Companion app (PHP):**
>
> Download `findling.tar.gz` (attached below, SHA-256 `155419ac0b66ddb0b048cb89ead7bcb62b651fbc45a7121d75c6b90cd54e375e`, signed with the same store key as every release). Then replace the app and upgrade:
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
