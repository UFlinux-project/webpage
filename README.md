# UFlinux website

Static website for UFlinux with localized routes. English supplies the source copy, and language catalogs supply available translations. Python 3.10+ builds full HTML documents, and HTMX 4.0.1 loaded from cdnjs progressively enhances internal links with mouseover preloading. Node.js 22+ runs the build-time minifiers.

## Build and preview

```sh
npm ci
python3 scripts/build.py
python3 -m http.server 8000 --directory dist
```

Production builds fetch the latest stable release from GitHub and fail when that call fails, so one commit publishes one version string. To publish the maintained production snapshot in data/releases.json instead, ask for it: `python3 scripts/build.py --snapshot-on-error` falls back on a rate limit, server error or connection failure and logs a warning. Invalid metadata always fails the build. For reproducible development without GitHub access:

```sh
python3 scripts/build.py --offline
python3 -m unittest discover -s tests -v
```

The offline fixture in `tests/release-fixture.json` is for tests and development only, and a test keeps it in step with the published release.

The suites are `unittest`, not `pytest`: `python3 -m unittest discover -s tests` is the whole command, and nothing needs installing beyond `npm ci`. Almost all of what the suite costs is the one build of every page that its `setUpClass` makes and that nearly every test then only reads. While editing markup, point that build at the tree you already have and skip the three tests that rebuild the site themselves:

```sh
UFLINUX_MARKUP_ONLY=1 python3 -m unittest discover -s tests
```

That skips the build and the three tests that do one of their own: about 55 s against the 250 s the full suite takes, the rest of it being four walks over every page, which parse each one for headings, links, icons and Open Graph tags. It reads `dist/` as it stands, and says so plainly if there is nothing there to read yet. `rm -rf dist` is the clean; the build stages a site in a `.build-*` directory and swaps it in at the end, so an interrupted build leaves the last good site standing.

## Existing Cloudflare Pages project

Set framework preset to None, build command to `python3 scripts/build.py`, output directory to `dist`, and production branch to `main`. Set `PYTHON_VERSION=3.13` and `SITE_ORIGIN=https://uflinux.org` in Pages build environment variables. The existing Git integration builds source changes.

Create a deploy hook for the production branch in Pages → Settings → Builds & deployments → Deploy hooks. Store its URL in this GitHub repository's Actions secret `CLOUDFLARE_PAGES_DEPLOY_HOOK`. The hourly/manual Refresh release downloads workflow compares GitHub metadata against the deployed `/releases.json` and invokes the hook only when it differs. The workflow first refreshes and commits data/releases.json using its built-in GITHUB_TOKEN with contents: write permission, then checks the deployed catalog and triggers the hook. Missing or late-added board assets are detected. Repository branch rules must permit this bot push. No extra personal token is required. Review Actions failures for API or hook issues; scheduled workflows may need re-enabling after prolonged repository inactivity.

The canonical origin defaults to https://uflinux.org. Change it through `SITE_ORIGIN` in Pages and the release workflow together. Set your Cloudflare domain redirect from www to the apex; Pages preview deployments should have Cloudflare's normal noindex behavior.

## Structure and maintenance

- `scripts/build.py`: localized page rendering and static wizard graph.
- `scripts/releases.py`: shared release normalization and refresh checker.
- `assets/`: optimized wallpaper, CSS and site JS. HTMX core and its preload/head extensions use pinned cdnjs URLs with subresource integrity and deferred loading.
- `scripts/minify.mjs`: minifies generated HTML and local CSS, JavaScript, and SVG files. The Python generator writes compact release JSON and sitemap XML.
- `tests/`: offline release fixture and route/catalog tests.

The wizard only recommends recognized assets actually present in the latest stable release. Unknown ISO/disk images appear in the list without recommendation. Results are noindex and omitted from the sitemap. Language links use full navigation to update document language reliably. External image downloads never use HTMX or preloading.

Write **UFLinux** in sentence text and **UFlinux** only where the wordmark itself is what is shown: the logo, the `.wordmark` spans, the ` · UFlinux` title suffix, `og:site_name`, the schema.org names and the repository names. Catalogues follow the same rule so a translated page cannot drift the other way.

Edit English source strings in the generator and run `python3 scripts/extract-locales.py`. It scans every Python file under `scripts/`, rewrites `po/uflinux-webpage.pot`, and prunes entries the sources no longer contain from every catalogue; `tests/test_site.py` asserts the template, the sources and every catalogue still agree. Update the Czech catalog by hand. Images link directly to GitHub Releases. The guide and navbar link to the matching language route on docs.uflinux.org. The last navbar item links to the Czech storefront from Czech pages and to the root storefront from other pages. Review hardware status copy when project support changes.

Artwork sources, adaptations, and licenses are credited on /credits/ and /cs/credits/. To recreate wallpaper assets, run `python3 scripts/prepare-assets.py` with Pillow and FFmpeg with libaom installed; production builds use the prepared assets. Preserve the original Ivy JPEG as the source for those derivatives.

The main site hosts `/favicon.svg`, `/favicon.png`, and `/favicon.ico` for all three UFlinux sites. The build derives the SVG from the logo at 32 × 32 pixels. To regenerate the matching raster fallbacks, use ImageMagick.

```sh
magick -background none -density 192 assets/logo.svg -resize 32x32 -strip PNG32:assets/favicon.png
magick assets/favicon.png -strip assets/favicon.ico
```

## Performance verification

Check home, downloads and guide in both languages after deployment at pagespeed.web.dev. Target 95+ for performance, accessibility, best practices and SEO; no deployed score is claimed by the local build. Test no-JS navigation, keyboard focus, browser back/forward, language changes and hover requests before release.

## Cloudflare Fonts

Ubuntu uses a Google Fonts stylesheet link with display=swap, which Cloudflare Fonts rewrites at the edge to serve fonts from your own domain. Enable **Cloudflare Fonts** for uflinux.org under **Speed → Settings** in the Cloudflare dashboard. This zone setting cannot be enabled by a static build. Without it (including localhost and pages.dev previews), the stylesheet loads directly from Google Fonts. Czech characters are included automatically by the font stylesheet.

After deployment, inspect the custom-domain network requests to verify Cloudflare rewrites font delivery to same-origin URLs. Do not infer activation from a local preview. Documentation: https://developers.cloudflare.com/speed/optimization/content/fonts/

Every published `/assets/` URL carries a `?v=` digest of that file's own bytes, so the build serves the whole directory as `public, max-age=31536000, immutable` and a rebuilt file cannot be hidden behind a name a browser already holds. `dist/_headers` keeps the two blocks apart: Cloudflare Pages applies every matching rule and joins repeated headers with a comma, so the broad `/*` block sets only the security headers and lets Pages' own revalidate-by-default answer stand for documents and for the two generated JSON files at the site root, `/releases.json` and `/language-routes.json`. The header links to a searchable language directory. Cards retain the current page when scripts run, and always link to localized homepages. English and native names and territory flags are in `po/language-cards.json`, mirrored in the docs.

Cloudflare Pages serves `dist/404.html` for every unmatched route, without a locale, so that one document stays source-language copy and offers the language directory as its way out; localising it means an `Accept-Language` decision at the edge, not a catalogue entry. Screenshots that the documentation site also publishes are compared byte for byte against `../docs/public/screenshots` during the build, so a re-encoded capture has to be copied across deliberately.

The build writes the minified stylesheet to `dist/assets/style.css`. Every document links to this stylesheet in the head, and HTMX keeps the loaded copy during navigation. The Ubuntu stylesheet loads with print media and switches to screen after loading, with display=swap. JavaScript-disabled browsers keep the system-font fallback and all navigation still works. Verify Cloudflare Fonts rewriting on the deployed custom domain.

The release status dot is green only when the build successfully fetches release metadata from GitHub. Snapshot fallback and offline builds use a neutral dot. This reflects the data source at build time, not a live browser connectivity check.

Open Graph metadata is rendered into every HTML document, including per-page title, description and canonical URL, locale alternatives, image type/dimensions/alt text, and matching Twitter cards. The default 1200×630 JPEG preview is derived from Dark Ivy and inherits its CC BY-SA 3.0 license (see Credits). The feature pages use dedicated JPEG previews from their lead screenshots.

The showcase uses full-resolution 10-bit SDR AVIF screenshots in `assets/screenshots/`. The build reads the intrinsic dimensions from `dimensions.json`. Use `encode_avif` in `scripts/prepare-assets.py` to prepare an sRGB capture, and `social_image` for its share preview. Keep the corresponding docs copies in sync when replacing an image. A locale with complete showcase translations gets localized feature pages, sitemap entries, and hreflang links. Feature routes with incomplete showcase translations display the English copy and stay out of the sitemap.

On localized Czech showcase pages, a Czech capture such as `installer-cs-welcome` is used when listed in `dimensions.json`. Supply a matching JPEG preview for a localized lead image. New sections added through `feature_details` use a marked English fallback while their translations are pending, so the existing localized showcase pages remain indexed.

Interface icons use Font Awesome Free 7.3.1 from cdnjs (core, solid and regular styles only), pinned with SRI. Stylesheets load asynchronously; icon space is reserved and text labels remain usable without icon fonts.

Icon layout regression: with Playwright available to Node and `dist/` served locally, run `node tests/icon-layout.cjs`. It delays Font Awesome CSS and fonts separately, then compares icon and surrounding element positions on English/Czech, mobile/desktop, downloads and wizard pages. Set `SITE_URL` or `TEST_CHROMIUM` to override the server or browser. The icon containers reserve both width and height in inline CSS before any CDN resource arrives.
