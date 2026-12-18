"""HEIC and HEIF through the hardened picture branch of extract/image.py (FMT-05).

A phone photograph from an iPhone arrives as HEIC, and since plan 31-07 the
picture branch opens it with pillow-heif registered as a Pillow plugin. The
registration is a module side effect of ``findling.extract.image``, next to the
bomb guard, so these tests import that module and nothing else.

Every picture here is written at test time with the HEIF encoder that ships in
the pillow-heif wheel (x265), from a canvas drawn in this file with DejaVu Sans
(``testdata/fonts``, licence in ``COPYING.dejavu``). No photograph of anybody,
no file from the internet, and nothing to keep in sync with a fixture on disk.

The engine is replaced by a stand in for ``subprocess.run`` exactly as in
test_ocr.py, so the path up to the engine call holds on every machine; the one
test that needs the real tesseract is marked and runs in the container. The
binding proof on both architectures is the image probe
``probe_image_ocr_heic.py`` in docker.yml.
"""

from __future__ import annotations

import shutil
from collections.abc import Callable
from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path

import pillow_heif
import pytest
from PIL import Image, ImageDraw, ImageFont

from findling.extract import dispatch, image, ocr
from findling.extract.errors import Reason, State

FONT = Path(__file__).resolve().parents[2] / "testdata" / "fonts" / "DejaVuSans.ttf"

# The word the engine has to find, made up so that it stands in no dictionary
# and in no other file of the repository, like the -quendel words of 31-05/06.
TERM = "fotoquendel"
SENTENCE = f"{TERM} im Kellerraum der Gemeinde"

# Over the minimum edge of 640 pixels and well under the aspect ratio cap, so
# the picture is a plausible document and reaches the engine.
PAGE = (1200, 300)

needs_engine = pytest.mark.skipif(
    shutil.which("tesseract") is None,
    reason="no tesseract on this machine; the container runs this test for real",
)


@dataclass(frozen=True, slots=True)
class _Finished:
    returncode: int = 0
    stdout: bytes = b""
    stderr: bytes = b""


@dataclass(slots=True)
class _Engine:
    """A stand in for the engine that records what it was given, as in test_ocr.py."""

    answers: Callable[[int], _Finished]
    calls: list[dict[str, object]] = field(default_factory=list)

    def run(self, argv: list[str], **options: object) -> _Finished:
        self.calls.append({"argv": argv, **options})
        return self.answers(len(self.calls) - 1)


def _install_engine(monkeypatch: pytest.MonkeyPatch) -> _Engine:
    engine = _Engine(lambda _number: _Finished(stdout=f"{SENTENCE}, Seite eins\n".encode()))
    monkeypatch.setattr(ocr.subprocess, "run", engine.run)
    return engine


def _handed_over(engine: _Engine) -> Image.Image:
    payload = engine.calls[0]["input"]
    assert isinstance(payload, bytes)
    return Image.open(BytesIO(payload))


def _bar_width(size: tuple[int, int]) -> int:
    """Width of the dark band, the left tenth of the canvas.

    test_an_orientation_of_six_turns_a_heic_once reads a pixel of the turned
    picture to tell a single turn from a double one, so the band has to stay
    the left tenth over the full height. The text moves out of its way, the
    band does not move.
    """
    return size[0] // 10


def _text_left(size: tuple[int, int]) -> int:
    """Where the sentence starts: clear of the dark band, with a margin."""
    return _bar_width(size) + size[0] // 100


def _canvas(size: tuple[int, int]) -> Image.Image:
    """A white RGB page with the sentence on it, left tenth dark so a turn would show.

    The band is drawn FIRST and the text starts to the right of it. Until
    2026-12-18 it was the other way round, and with the sentence starting at a
    twentieth the band covered the first characters of TERM, the one word the
    engine cases search for: measured with tesseract 5.5.0, the page read
    "oquendel im Kellerraum der Gemeinde". Those three cases could therefore
    never pass with a real engine, and nothing said so, because they skip
    wherever tesseract is missing (issue #82).
    """
    picture = Image.new("RGB", size, color="white")
    draw = ImageDraw.Draw(picture)
    font = ImageFont.truetype(str(FONT), max(12, size[1] // 6))
    draw.rectangle((0, 0, _bar_width(size), size[1]), fill="black")
    draw.text((_text_left(size), size[1] // 3), SENTENCE, fill="black", font=font)
    return picture


def _heic(tmp_path: Path, name: str, size: tuple[int, int] = PAGE, orientation: int | None = None) -> Path:
    """A HEIC written by the encoder in the pillow-heif wheel."""
    path = tmp_path / name
    with _canvas(size) as picture:
        extra: dict[str, object] = {}
        if orientation is not None:
            exif = Image.Exif()
            exif[0x0112] = orientation
            extra["exif"] = exif.tobytes()
        pillow_heif.from_pillow(picture).save(path, quality=80, **extra)
    return path


def _jpeg(tmp_path: Path, name: str, size: tuple[int, int] = PAGE, orientation: int | None = None) -> Path:
    """The same canvas as a JPEG, the reference every HEIC verdict is compared with."""
    path = tmp_path / name
    with _canvas(size) as picture:
        extra: dict[str, object] = {}
        if orientation is not None:
            exif = Image.Exif()
            exif[0x0112] = orientation
            extra["exif"] = exif.tobytes()
        picture.save(path, format="JPEG", quality=80, **extra)
    return path


def test_a_heic_opens_as_heif_after_the_import(tmp_path: Path) -> None:
    path = _heic(tmp_path, "klein.heic", (400, 200))

    with Image.open(path) as picture:
        assert picture.format == "HEIF"
        assert picture.size == (400, 200)


def test_the_opener_is_registered_with_the_four_options() -> None:
    # Pitfall 11: no thumbnail may stand in for the picture, no depth or
    # auxiliary image is decoded at all, and one decoder thread lives under
    # RLIMIT_AS (assumption A5). The library defaults are True, True, True and 4.
    assert pillow_heif.options.THUMBNAILS is False
    assert pillow_heif.options.DEPTH_IMAGES is False
    assert pillow_heif.options.AUX_IMAGES is False
    assert pillow_heif.options.DECODE_THREADS == 1


def test_a_heic_reaches_the_engine_upright_and_whole(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    engine = _install_engine(monkeypatch)

    outcome = image.extract_image(str(_heic(tmp_path, "seite.heic")))

    assert outcome.state is State.INDEXED
    assert TERM in outcome.text
    assert len(engine.calls) == 1
    with _handed_over(engine) as handed:
        assert handed.size == PAGE
        assert handed.mode == "L"


@pytest.mark.parametrize("mime", ["image/heic", "image/heif"])
def test_a_heic_is_judged_onto_the_picture_branch(mime: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Plan 31-10: the way a queued photo takes in the child, judge on the
    # mimetype Nextcloud stored, the OCR route, and Pillow with the HEIF plugin
    # rather than pdfium, because the mimetype is a picture type.
    engine = _install_engine(monkeypatch)
    path = _heic(tmp_path, "seite.heic")

    assert dispatch.judge(mime, path.stat().st_size) is dispatch.Route.OCR

    outcome = dispatch.extract(str(path), mime, path.stat().st_size)

    assert outcome.state is State.INDEXED
    assert TERM in outcome.text
    assert len(engine.calls) == 1


@needs_engine
@pytest.mark.parametrize("mime", ["image/heic", "image/heif"])
def test_the_engine_reads_the_word_of_a_heic_through_judge(mime: str, tmp_path: Path) -> None:
    path = _heic(tmp_path, "seite.heic")

    outcome = dispatch.extract(str(path), mime, path.stat().st_size)

    assert outcome.state is State.INDEXED
    assert TERM in outcome.text.lower()


@needs_engine
def test_the_engine_reads_the_word_of_a_heic(tmp_path: Path) -> None:
    outcome = image.extract_image(str(_heic(tmp_path, "seite.heic")))

    assert outcome.state is State.INDEXED
    assert TERM in outcome.text.lower()


@pytest.mark.parametrize("declared_over", [1.5, 3.0], ids=["warning-range", "error-range"])
def test_a_heic_over_the_pixel_cap_gets_the_verdict_of_a_jpeg(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, declared_over: float
) -> None:
    # The cap is lowered instead of writing a fifty megapixel file, which would
    # allocate the memory the rule exists to prevent. Pillow warns from
    # MAX_IMAGE_PIXELS on and raises at twice it; both halves are covered, and
    # the JPEG of the same size is the reference.
    engine = _install_engine(monkeypatch)
    cap = int(PAGE[0] * PAGE[1] / declared_over)
    monkeypatch.setattr(image, "_MAX_PIXELS", cap)
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", cap)

    heic = image.extract_image(str(_heic(tmp_path, "gross.heic")))
    jpeg = image.extract_image(str(_jpeg(tmp_path, "gross.jpg")))

    assert (heic.state, heic.reason) == (State.SKIPPED, Reason.TOO_LARGE)
    assert (heic.state, heic.reason, heic.detail) == (jpeg.state, jpeg.reason, jpeg.detail)
    assert engine.calls == []


def test_a_heic_cut_at_the_end_is_corrupt_and_not_a_crash(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # The header parses, the pixel data is gone: libheif reports that as a
    # ValueError from load() (31-RESEARCH, Muster 7), not as the OSError every
    # other decoder of this branch raises.
    engine = _install_engine(monkeypatch)
    whole = _heic(tmp_path, "ganz.heic").read_bytes()
    cut = tmp_path / "abgeschnitten.heic"
    cut.write_bytes(whole[: len(whole) // 2])

    outcome = image.extract_image(str(cut))

    assert outcome.state is State.FAILED
    assert outcome.reason is Reason.CORRUPT
    assert outcome.detail == "builtins.ValueError"
    assert engine.calls == []


def test_a_heic_cut_in_its_header_is_what_an_unidentified_picture_is(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # 300 bytes keep the ftyp box and part of the meta box; the plugin refuses
    # it while opening, which Pillow reports as UnidentifiedImageError.
    engine = _install_engine(monkeypatch)
    whole = _heic(tmp_path, "ganz.heic").read_bytes()
    cut = tmp_path / "kopf.heic"
    cut.write_bytes(whole[:300])

    outcome = image.extract_image(str(cut))

    assert outcome.state is State.FAILED
    assert outcome.reason is Reason.CORRUPT
    assert outcome.detail == "PIL.UnidentifiedImageError"
    assert engine.calls == []


def test_an_orientation_of_six_turns_a_heic_once(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # libheif applies the turn the encoder wrote and the plugin sets the EXIF
    # orientation back to 1, so exif_transpose in the branch must not turn the
    # picture a second time. The reference is the JPEG of the same canvas with
    # the same orientation, which the branch turns exactly once.
    engine = _install_engine(monkeypatch)
    image.extract_image(str(_jpeg(tmp_path, "hochkant.jpg", orientation=6)))
    image.extract_image(str(_heic(tmp_path, "hochkant.heic", orientation=6)))

    assert len(engine.calls) == 2
    sizes = []
    dark_left = []
    for number in range(2):
        payload = engine.calls[number]["input"]
        assert isinstance(payload, bytes)
        with Image.open(BytesIO(payload)) as handed:
            sizes.append(handed.size)
            # The dark band was the left tenth of the canvas; turned by 270
            # degrees (orientation 6) it is the top tenth.
            dark_left.append(handed.getpixel((handed.size[0] // 2, 2)))
    assert sizes[0] == sizes[1] == (PAGE[1], PAGE[0])
    assert dark_left[0] == dark_left[1]


def test_the_dark_band_leaves_the_search_word_readable() -> None:
    """The band must not touch TERM, the word every engine case looks for.

    This is the guard for issue #82. The band used to be painted over the
    sentence, which covered the first characters of TERM, and the three engine
    cases could not pass with a real engine. Nothing said so, because they skip
    wherever tesseract is missing, so the picture itself is held here, without
    an engine: the word has to begin clear of the band, and the whole sentence
    has to stay on the page.
    """
    picture = _canvas(PAGE)
    draw = ImageDraw.Draw(picture)
    font = ImageFont.truetype(str(FONT), max(12, PAGE[1] // 6))
    start = (_text_left(PAGE), PAGE[1] // 3)
    term = draw.textbbox(start, TERM, font=font)
    sentence = draw.textbbox(start, SENTENCE, font=font)
    picture.close()

    assert term[0] > _bar_width(PAGE), "the dark band covers the first characters of the search word"
    assert sentence[2] < PAGE[0], "the sentence runs off the right edge of the page"


def test_the_dark_band_still_covers_the_left_tenth() -> None:
    """The other half of the same picture: the band is why a turn shows.

    Moving the text was the fix; moving the band would break
    test_an_orientation_of_six_turns_a_heic_once, which reads a pixel of the
    turned page. So the band is held here too: black at the left edge over the
    full height, white right of it where the text starts.
    """
    with _canvas(PAGE) as picture:
        bar = _bar_width(PAGE)
        assert picture.getpixel((bar // 2, 2)) == (0, 0, 0)
        assert picture.getpixel((bar // 2, PAGE[1] - 2)) == (0, 0, 0)
        assert picture.getpixel((bar + 2, 2)) == (255, 255, 255)


def test_the_estimate_of_a_heif_is_larger_than_of_a_jpeg(tmp_path: Path) -> None:
    with Image.open(_heic(tmp_path, "a.heic")) as heic, Image.open(_jpeg(tmp_path, "a.jpg")) as jpeg:
        assert heic.size == jpeg.size
        assert heic.mode == jpeg.mode == "RGB"
        assert image._estimated_bytes(heic) > image._estimated_bytes(jpeg)


def test_a_heic_over_the_free_address_space_is_too_large(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Between the two estimates: the JPEG fits, the HEIC does not. A HEIC has
    # no draft, so its decoded size is the size of the file and no other child
    # under the same cap reads it: a decision an admin can act on, not a death
    # (Pitfall 12).
    engine = _install_engine(monkeypatch)
    heic_path = _heic(tmp_path, "foto.heic")
    jpeg_path = _jpeg(tmp_path, "foto.jpg")
    with Image.open(heic_path) as heic, Image.open(jpeg_path) as jpeg:
        room = (image._estimated_bytes(heic) + image._estimated_bytes(jpeg)) // 2
    monkeypatch.setattr(image, "_address_space_room", lambda: room)

    heic_outcome = image.extract_image(str(heic_path))
    jpeg_outcome = image.extract_image(str(jpeg_path))

    assert (heic_outcome.state, heic_outcome.reason) == (State.SKIPPED, Reason.TOO_LARGE)
    assert jpeg_outcome.state is State.INDEXED
    assert len(engine.calls) == 1


# ---------------------------------------------------------------------------
# The measured model of the HEIF estimate (owner decision at the checkpoint of
# plan 31-07). The figures are the medians of docker.yml run 38124726627, with
# the malloc arenas of the extraction child limited to one, in MiB.
# ---------------------------------------------------------------------------

_MIB = 1024 * 1024

# Size, growth of VmPeak over the whole branch under the cap, and the address
# space the child had used before it (cap minus room), per architecture.
_MEASURED = {
    12: ((4032, 3024), 154.1),
    24: ((5712, 4284), 218.0),
    48: ((8064, 6048), 357.8),
}
_CAP_MIB = 512
_START_MIB = {"amd64": 73.0, "arm64": 65.7}


# The working copy for the engine: at most 3500 pixels on the long edge, a
# 4:3 photo then has 3500 x 2625, in four bytes of colour and one of grey.
_SCALED_PIXELS = 3500 * 2625


def _bound_of_the_need(pixels: int) -> float:
    """An upper bound of what the branch needs at any size, in MiB.

    The load line (32.0 MiB plus 7.00 bytes per pixel, exact at all three
    measured sizes) plus the scaled working copy and its grey copy that come
    after the load, five bytes for each pixel of the scaled picture.
    """
    return 32.0 + 7.0 * pixels / _MIB + 5 * min(pixels, _SCALED_PIXELS) / _MIB


@pytest.mark.parametrize("megapixels", sorted(_MEASURED))
def test_the_bound_lies_over_the_measurement(megapixels: int) -> None:
    (width, height), needed = _MEASURED[megapixels]

    assert _bound_of_the_need(width * height) >= needed


@pytest.mark.parametrize("megapixels", sorted(_MEASURED))
def test_the_model_lies_over_every_measured_need(megapixels: int) -> None:
    (width, height), needed = _MEASURED[megapixels]

    assert image._heif_estimate(width, height, "RGB") / _MIB > needed


@pytest.mark.parametrize("arch", sorted(_START_MIB))
@pytest.mark.parametrize("megapixels", [12, 24, 48])
def test_twelve_twenty_four_and_forty_eight_megapixels_fit_a_fresh_child(arch: str, megapixels: int) -> None:
    # The room a fresh extraction child has under the default cap of 512 MiB,
    # measured; the photo sizes of an iPhone have to fit it, which a factor of
    # 5.5 (what the rule of the plan gave) did not for 24 MP.
    (width, height), _needed = _MEASURED[megapixels]
    room = (_CAP_MIB - _START_MIB[arch]) * _MIB

    assert image._heif_estimate(width, height, "RGB") <= room


def test_there_is_no_size_where_the_model_says_fits_and_the_branch_does_not() -> None:
    # The gap of the factor 3 between 36 and 38 MP, closed for every size up to
    # the pixel cap: wherever the model is at or under a room, the measured
    # need is under it as well, because the model lies over the need everywhere.
    for megapixels in range(1, image._MAX_PIXELS // 1_000_000 + 1):
        pixels = megapixels * 1_000_000
        width = int((pixels * 4 / 3) ** 0.5)
        height = pixels // width
        assert image._heif_estimate(width, height, "RGB") / _MIB > _bound_of_the_need(width * height), megapixels


def test_a_mode_with_alpha_is_estimated_higher_than_rgb() -> None:
    assert image._heif_estimate(4032, 3024, "RGBA") > image._heif_estimate(4032, 3024, "RGB")


@pytest.mark.parametrize(("spare", "fits"), [(0, True), (-1, False)])
def test_the_verdict_turns_exactly_at_the_estimate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, spare: int, fits: bool
) -> None:
    engine = _install_engine(monkeypatch)
    path = _heic(tmp_path, "grenze.heic")
    monkeypatch.setattr(image, "_address_space_room", lambda: image._heif_estimate(*PAGE, "RGB") + spare)

    outcome = image.extract_image(str(path))

    if fits:
        assert outcome.state is State.INDEXED
        assert len(engine.calls) == 1
    else:
        assert (outcome.state, outcome.reason) == (State.SKIPPED, Reason.TOO_LARGE)
        assert engine.calls == []
