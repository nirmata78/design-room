"""SD-11 photo & video sharing — the one source of the video and the written design (issue #5 format).
    python3 gen.py      → ../video-slides.html + ../<stem>.script.md (build intermediates) and
                          ../../SD-11_Photo_Sharing_Reference_Design.md (tracked, GitHub Pages ready)
Run through the kit's ref_solution.py (deck / markdown stages); diagrams first (ref_solution.py diagrams SD-11)."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]                                            # the solution folder
sys.path.insert(0, str(ROOT.parents[1] / ".claude/skills/reference-solution/kit"))
sys.path.insert(0, str(HERE))
import dsl  # noqa: E402

dsl.META.update(
    title="SD-11 photo sharing: slides", stem="photo-sharing-reference",
    heading="# SD-11 Photo & video sharing: reference solution (Staff L6/L7)",
    svg=str(ROOT / "video" / "svg"),
    say="API=A-P-I HTTPS=H-T-T-P-S ID=I-D IDs=I-Ds CDN=C-D-N CDNs=C-D-Ns CPU=C-P-U GCS=G-C-S "
        "TB=terabytes GB=gigabytes MB=megabytes Tbps=terabits-a-second "
        "HEIC=heek WebP=web-P AVIF=ay-vif "
        "libvips=lib-vips ImageMagick=Image-Magick PostgreSQL=Postgres-Q-L Kafka=Kahf-kah "
        "410=four-ten "
        "SLI=S-L-I",
    md=dict(title="SD-11 · Photo & video sharing — reference design",
            description="Upload, store and serve photos to a global audience: bytes straight from the phone to object storage "
                        "and out through the CDN, facts through an idempotent API, sizes made asynchronously, storage tiered by "
                        "age, and a delete that really stops serving — a Staff-level system design answer, driven by interviewer challenges.",
            question_id="SD-11", level="Staff L6/L7", tags=["blob-storage", "cdn", "media-pipeline", "idempotency", "c4"],
            lede="Bytes and facts travel separately. The bytes go from the phone to object storage and out through the CDN, and "
                 "never through a server of ours; our services only sign, record and decide. Then the bill, not the traffic, "
                 "shapes the rest."))
dsl.props(S1="never-lose-a-photo", S2="one-upload-one-photo", S3="deleted-stays-hidden", L1="visible-in-5s", L2="every-view-renders")

import ch1, ch2, ch3, ch4, ch5_6  # noqa: E401,E402,F401

n, pages = dsl.write(ROOT / "video")
md = dsl.write_reference_markdown(ROOT / "SD-11_Photo_Sharing_Reference_Design.md")
tot = sum(dsl.words(p) for p in "CIVN")
print("slides", n, "frames", pages, "words", {p: dsl.words(p) for p in "CIVN"}, "total", tot, "≈ min", round(tot * 0.505 / 60, 1))
print("by chapter", dsl.words_by_chapter())
print("markdown", md.name)
