"""Compare BPC on real print profiles. Pass the reference build and TeX colorprofiles directory."""
import argparse
import subprocess
import tempfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True, help="root containing src/ and full/")
    parser.add_argument("--profiles", type=Path, required=True, help="contains FOGRA39L_coated.icc and sRGB.icc")
    parser.add_argument("--bloodmagick", type=Path, default=Path("build/bloodmagick"))
    opts = parser.parse_args()
    im = opts.reference / "full/bin/magick"
    src = opts.reference / "src"
    srgb = src / "config/sRGB.icm"
    fogra = opts.profiles / "FOGRA39L_coated.icc"
    with tempfile.TemporaryDirectory() as d:
        rgb = Path(d) / "photo.tif"
        print_jpg = Path(d) / "print.jpg"
        subprocess.run([im, src / "www/image/mountains.jpg", "-resize", "240x160", "-strip",
                        "-profile", srgb, rgb], check=True)
        subprocess.run([im, rgb, "-profile", fogra, "-quality", "95", print_jpg], check=True)

        def samples(tool, image, profile, intent, bpc, channels):
            out = Path(d) / "converted.tif"
            subprocess.run([tool, image, "-intent", intent, bpc, "-profile", profile,
                            "-depth", "8", out], check=True, timeout=60)
            return subprocess.check_output([im, out, "-depth", "8", channels + ":-"])

        for image, target, channels in [(print_jpg, srgb, "rgb"), (rgb, fogra, "cmyk"),
                                        (rgb, src / "config/cmyk.icm", "cmyk"),
                                        (rgb, opts.profiles / "sRGB.icc", "rgb")]:
            for intent in ("relative", "perceptual", "saturation"):
                errors = []
                for option in ("+black-point-compensation", "-black-point-compensation"):
                    args = image, target, intent, option, channels
                    ref = samples(im, *args)
                    ours = samples(opts.bloodmagick, *args)
                    errors.append(max(abs(x - y) for x, y in zip(ref, ours, strict=True)))
                print(image.name, target.name, intent, "off/on:", *errors, flush=True)
                if max(errors) > 3:
                    raise SystemExit("ICC error exceeds 3 levels")


if __name__ == "__main__":
    main()
