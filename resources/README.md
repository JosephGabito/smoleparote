# SmoleParote App Icon

This directory holds the source art and generated icon file for the macOS app bundle.

Current files:

- `parrot_8197029.png` — current source art
- `AppIcon.icns` — generated macOS icon file used by `py2app`

The current source PNG is already square (`512x512`) and works well for local builds.
For a public release, prefer regenerating the icon from a real `1024x1024` square source image.

## Expected packaging file

The bundle build looks for:

```text
resources/AppIcon.icns
```

That file is already present in the repo. Regenerate it only if the source art changes.

## Regenerate `AppIcon.icns`

Required tools:

- `sips`
- `iconutil`

Both are standard macOS command-line tools.

For the cleanest result, start from a real `1024x1024` square PNG.
If you only have the current `512x512` source, this flow creates a temporary upscaled file first. For public release quality, replace that temporary file with a true `1024x1024` export when you have one.

From the repo root:

```bash
cd resources
mkdir -p AppIcon.iconset

# Create a working 1024x1024 source.
# Replace this file with a true 1024x1024 export before a public release if possible.
sips -z 1024 1024 parrot_8197029.png --out parrot_1024.png

sips -z 16 16   parrot_1024.png --out AppIcon.iconset/icon_16x16.png
sips -z 32 32   parrot_1024.png --out AppIcon.iconset/icon_16x16@2x.png
sips -z 32 32   parrot_1024.png --out AppIcon.iconset/icon_32x32.png
sips -z 64 64   parrot_1024.png --out AppIcon.iconset/icon_32x32@2x.png
sips -z 128 128 parrot_1024.png --out AppIcon.iconset/icon_128x128.png
sips -z 256 256 parrot_1024.png --out AppIcon.iconset/icon_128x128@2x.png
sips -z 256 256 parrot_1024.png --out AppIcon.iconset/icon_256x256.png
sips -z 512 512 parrot_1024.png --out AppIcon.iconset/icon_256x256@2x.png
sips -z 512 512 parrot_1024.png --out AppIcon.iconset/icon_512x512.png
sips -z 1024 1024 parrot_1024.png --out AppIcon.iconset/icon_512x512@2x.png

iconutil -c icns AppIcon.iconset -o AppIcon.icns
rm -rf AppIcon.iconset
rm -f parrot_1024.png
```

## Notes

- `AppIcon.icns` is a generated file. Do not hand-edit it.
- If you replace the source art, keep the new source square.
- After regenerating, run `git status` and verify that only the intended icon artifacts changed.
- macOS packaging is happiest with a simple, readable icon silhouette at small sizes.
