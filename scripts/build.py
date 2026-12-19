"""Build complete static documents. Builds use live release metadata or a maintained production snapshot.

Naming rule for this site's own copy: write UFLinux in sentence text, and UFlinux only
where the wordmark is what is shown — the logo, the `.wordmark` spans, the ` · UFlinux`
title suffix, `og:site_name`, the schema.org names and the repository names. The
catalogues follow the same rule, so a translated page cannot drift the other way.
"""
import hashlib, html, json, os, re, shutil, subprocess, sys
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory

from language_picker import button as language_button, picker as language_picker
from parent_catalog import parent_of
from releases import ARCHES, REPO, TARGETS, latest, load_snapshot
from showcase import build_showcase, screenshot, showcase_messages
ROOT=Path(__file__).resolve().parents[1]
FALLBACK_ICONS=('favicon.ico','favicon.png')
origin=os.getenv('SITE_ORIGIN','https://uflinux.org').rstrip('/')
if '--offline' in sys.argv:
    catalog=load_snapshot(ROOT/'tests/release-fixture.json')
    catalog_source='snapshot'
else:
    # The fallback has to be asked for: a Pages build that cannot reach GitHub fails
    # and keeps serving the last good deploy instead of an undeclared older release.
    catalog,catalog_source=latest(ROOT/'data/releases.json',
                                  snapshot_on_error='--snapshot-on-error' in sys.argv)

def require_node_modules():
    """The Python build still shells out to Node, so say so before ERR_MODULE_NOT_FOUND does."""
    packages=json.loads((ROOT/'package.json').read_text()).get('devDependencies',{})
    missing=sorted(name for name in packages if not (ROOT/'node_modules'/name/'package.json').is_file())
    if missing:
        sys.exit('Missing Node modules: '+', '.join(missing)
                 +'\nRun npm ci in '+str(ROOT)+' first; scripts/read-catalogs.mjs and'
                 ' scripts/minify.mjs need them.')
require_node_modules()

LOCALES = json.loads((ROOT / 'po/locales.json').read_text())
LANGUAGE_CARDS = json.loads((ROOT / 'po/language-cards.json').read_text())
MESSAGES = json.loads(subprocess.check_output(['node', str(ROOT / 'scripts/read-catalogs.mjs')]))

def translation(lang, english):
    translated = MESSAGES.get(lang, {}).get(english)
    if not translated:
        translated = MESSAGES.get(parent_of(lang), {}).get(english)
    return translated

def localized(lang, english):
    translated = translation(lang, english)
    if not translated:
        return english
    value = html.escape(translated, quote=True)
    for tag in ('<br>', '<code>', '</code>'):
        if tag in english:
            value = value.replace(html.escape(tag), tag)
    return value

SHOWCASE_MESSAGES = showcase_messages()
FEATURE_LOCALES = tuple(
    lang for lang in LOCALES
    if lang == 'en' or all(translation(lang, message) for message in SHOWCASE_MESSAGES)
)

def og_locale(lang):
    return 'en_GB' if lang == 'en' else LOCALES[lang]['locale'].split('.')[0]

def prefix_for(lang):
    return '' if lang == 'en' else '/' + LOCALES[lang]['tag'].lower()

def asset_urls(root):
    """Published asset URLs carry a digest of their own bytes, so /assets/* can be immutable."""
    urls={}
    for file in sorted((root/'assets').rglob('*')):
        if file.is_file():
            url='/'+file.relative_to(root).as_posix()
            urls[url]=f'{url}?v={hashlib.sha256(file.read_bytes()).hexdigest()[:12]}'
    return urls

def a(path):
    url='/assets/'+path
    if url not in asset: raise FileNotFoundError(path)
    return asset[url]
def esc(s): return html.escape(str(s),quote=True)
def icon(name,style='solid'):
    return f'<span class="site-icon site-icon-{name}" aria-hidden="true"><i class="fa-{style} fa-{name}"></i></span>'

def structured_data(lang, route, canonical, title, description):
    site_id = origin + '/#website'
    software_id = origin + '/#software'
    page = {
        '@type': 'CollectionPage' if route == '/downloads/' else 'WebPage',
        '@id': canonical + '#webpage',
        'url': canonical,
        'name': title,
        'description': description,
        'inLanguage': LOCALES[lang]['tag'],
        'isPartOf': {'@id': site_id},
    }
    graph = [page]
    if route == '/':
        graph.append({
            '@type': 'WebSite',
            '@id': site_id,
            'url': origin + '/',
            'name': 'UFlinux',
            'inLanguage': [locale['tag'] for locale in LOCALES.values()],
        })
    if route in ('/', '/downloads/'):
        page['mainEntity'] = {'@id': software_id}
        graph.append({
            '@type': 'OperatingSystem',
            '@id': software_id,
            'name': 'UFlinux',
            'url': origin + '/',
            'sameAs': REPO,
            'softwareVersion': catalog['tag'],
            'downloadUrl': origin + prefix_for(lang) + '/downloads/',
            'softwareHelp': {'@id': 'https://docs.uflinux.org/#website'},
        })
    return json.dumps({'@context': 'https://schema.org', '@graph': graph},
                      separators=(',', ':')).replace('<', r'\u003c')

sitemap=[]
# Every page pulls a font stylesheet from Google and icon styles and htmx from cdnjs, so
# the connection is opened while the parser still reads the head. Cloudflare Fonts rewrites
# the Google link to same-origin when it is enabled for the zone, which leaves the two
# Google hints unused but harmless.
preconnect = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
              '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
              '<link rel="preconnect" href="https://cdnjs.cloudflare.com" crossorigin>'
              '<link rel="dns-prefetch" href="https://fonts.googleapis.com">'
              '<link rel="dns-prefetch" href="https://fonts.gstatic.com">'
              '<link rel="dns-prefetch" href="https://cdnjs.cloudflare.com">')
def render(lang,route,title,description,body,index=True,*,alternate_locales=None,social=None):
    cs=lang=='cs'
    title, description = html.unescape(title), html.unescape(description)
    def tr(en): return localized(lang,en)
    prefix=prefix_for(lang)
    url=prefix+route
    canonical=origin+url
    json_ld=(
        '<script type="application/ld+json">'
        + structured_data(lang, route, canonical, title, description)
        + '</script>'
    ) if index else ''
    tag = LOCALES[lang]['tag']
    direction = LOCALES[lang]['dir']
    label = esc(LOCALES[lang]['name'])
    # A 404 has no canonical of its own: pointing it at the site root would have the page
    # declare itself a duplicate of the home page, and it already says noindex,follow.
    error = route == '/404/'
    canonical_link = '' if error else f'<link rel="canonical" href="{canonical}">'
    og_url = '' if error else f'<meta property="og:url" content="{canonical}">'
    seo_locales = LOCALES if alternate_locales is None else alternate_locales
    alternates = ''.join(
        f'<link rel="alternate" hreflang="{LOCALES[code]["tag"]}" href="{origin}{prefix_for(code)}{route}">'
        for code in seo_locales
    ) if index else ''
    x_default = f'<link rel="alternate" hreflang="x-default" href="{origin}{route}">' if index else ''
    picker_link = language_button(prefix + '/languages/', route, tr('Select language'),
                                  label, icon('language'), missing=route == '/404/')
    picker_styles = f'<link rel="stylesheet" href="{a("language-picker.css")}">' if route == '/languages/' else ''

    nav=[('/',tr('Overview')),('/downloads/',tr('Downloads')),('/guide/',tr('Get started'))]
    docs_origin='https://docs.uflinux.org'+prefix+'/'
    store_origin='https://store.uflinux.org'+('/cs/' if cs else '/')
    navhtml=''.join(f'<a href="{prefix+p}"'+(' aria-current="page"' if route==p else '')+f'>{label}</a>' for p,label in nav)+f'<a href="{docs_origin}" hx-boost="false">{tr("Documentation")}</a>'+f'<a href="{store_origin}" hx-boost="false">{tr("Store")}</a>'
    social_path, social_alt = social or ('og-image.jpg', tr('Dark Ivy wallpaper: dark leaves with water droplets'))
    social_url = origin + a(social_path)
    document=f"""<!doctype html>
<html lang="{tag}" dir="{direction}" prefix="og: https://ogp.me/ns#"><head hx-head="merge">
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} · UFlinux</title><meta name="description" content="{esc(description)}">
{json_ld}
<meta name="theme-color" content="#191919"><meta name="color-scheme" content="dark">
{canonical_link}
{alternates}
{x_default}
<meta property="og:title" content="{esc(title)} · UFlinux"><meta property="og:description" content="{esc(description)}">
<meta property="og:type" content="website">{og_url}
<meta property="og:site_name" content="UFlinux">
<meta property="og:locale" content="{og_locale(lang)}"><meta property="og:locale:alternate" content="{'en_GB' if cs else 'cs_CZ'}">
<meta property="og:image" content="{social_url}">
<meta property="og:image:type" content="image/jpeg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{social_alt}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{esc(title)} · UFlinux">
<meta name="twitter:description" content="{esc(description)}"><meta name="twitter:image" content="{social_url}">
<meta name="twitter:image:alt" content="{social_alt}">
<link rel="icon" href="/favicon.ico" type="image/vnd.microsoft.icon" sizes="32x32">
<link rel="icon" href="/favicon.png" type="image/png" sizes="32x32">
<link rel="icon" href="/favicon.svg" type="image/svg+xml" sizes="any">
<link rel="stylesheet" href="{a('style.css')}" hx-preserve="true" id="site-styles">
{picker_styles}
<script defer src="{a('language-picker.js')}"></script>
{preconnect}
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Ubuntu:wght@400;500;700&amp;display=swap" media="print" onload="&quot;use strict&quot;; this.onload=null; this.media='all';" hx-preserve="true" id="ubuntu-fonts">
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/7.3.1/css/fontawesome.min.css" integrity="sha384-m8DKa0MtZAZlyNgF18TSkQRYTPDY0sEELpwK2YijfYnVFH8kxiaO6hvopM168nue" crossorigin="anonymous" media="print" onload="&quot;use strict&quot;; this.onload=null; this.media='all';" hx-preserve="true" id="fa-fontawesome">
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/7.3.1/css/solid.min.css" integrity="sha384-p/nJzgOJxEnSeUkMQ0nk5oPsUT5x8eOWi6pxU2ls9qcO9B78dCvZk0JSAOXWXUQN" crossorigin="anonymous" media="print" onload="&quot;use strict&quot;; this.onload=null; this.media='all';" hx-preserve="true" id="fa-solid">
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/7.3.1/css/regular.min.css" integrity="sha384-2RNNQHI9yrjVDjr8zReHCzBa25B4jlokRSel4Cnp9s+PCUDvwxBq8ZbIODO51CZL" crossorigin="anonymous" media="print" onload="&quot;use strict&quot;; this.onload=null; this.media='all';" hx-preserve="true" id="fa-regular">
<meta name="htmx-config" content='{{"allowEval":false,"allowScriptTags":false,"preload":{{"autoBoost":false}}}}'>
{'' if index else '<meta name="robots" content="noindex,follow">'}
<script defer src="https://cdnjs.cloudflare.com/ajax/libs/htmx/4.0.1/htmx.min.js" integrity="sha384-Qp9rdC8H7EqOoX+nR0P3RPG2Noji+qdwJlGpfzwQJsfOpp3sGwIdSP9xO3+UlEhn" crossorigin="anonymous"></script><script defer src="https://cdnjs.cloudflare.com/ajax/libs/htmx/4.0.1/ext/hx-preload.min.js" integrity="sha384-7gaXKgQyxJfh9ekNnYPYQ27fsBHx1Qgya7sMCEFLlsW57R8l6rEnCWO8ucRcmYrP" crossorigin="anonymous"></script>
<script defer src="https://cdnjs.cloudflare.com/ajax/libs/htmx/4.0.1/ext/hx-head.min.js" integrity="sha384-mvnUtszG0CziW1z/k9JYg2OpRWyy4FOsdzv9SINg91JArmMOAfzy0+xvC0wnFEBy" crossorigin="anonymous"></script><script defer src="{a('site.js')}"></script>
</head><body>
<a class="skip" href="#main">{tr('Skip to content')}</a>
<div id="page" data-language="{lang}" hx-history-elt hx-boost:inherited="true" hx-target:inherited="#page" hx-select:inherited="#page" hx-swap:inherited="outerHTML" hx-preload:inherited="mouseover">
<header class="header"><a class="brand" href="{prefix}/"><img src="{a('logo.svg')}" width="35" height="35" alt=""><span class="wordmark">UFlinux.</span></a>
<nav aria-label="{tr('Main navigation')}">{navhtml}</nav>
<div class="language-switcher" hx-ignore>{picker_link}</div></header>
<main id="main" tabindex="-1">{body}</main>
<footer><div><a class="brand" href="{prefix}/"><span class="wordmark">UFlinux.</span></a><p>{tr('A small system. Room for your ideas.')}</p></div>
<div class="footer-links"><a href="{REPO}" hx-boost="false">GitHub ↗</a><a href="{REPO}/issues" hx-boost="false">{tr('Report an issue')} ↗</a>
<a href="{prefix}/features/">{tr('Features')}</a><a href="{prefix}/credits/">{tr('Artwork & licenses')}</a></div><small>© {tr('UFLinux contributors')} · {tr('Built in the open.')}</small></footer>
</div></body></html>"""
    # Keep source translations readable; replace decorative symbols at render time.
    document=document.replace(' ↓</a>',' '+icon('download')+'</a>')
    for symbol,name in (('↗','arrow-up-right-from-square'),('↓','arrow-down'),('←','arrow-left'),('◐','circle-half-stroke')):
        document=document.replace(symbol,icon(name))
    destination=OUT/url.lstrip('/')/'index.html'
    destination.parent.mkdir(parents=True,exist_ok=True); destination.write_text(document.replace('hx-boost="false"', 'hx-boost="false" hx-preload=""'))
    if index: sitemap.append(url)

def build_language(lang):
    pre=prefix_for(lang)
    docs='https://docs.uflinux.org'+pre+'/'
    def t(en): return localized(lang,en)
    def link(route,label,cls='button'):
        return f'<a class="{cls}" href="{pre}{route}">{label}</a>'
    def intro(kicker,title,text):
        return f'<section class="intro"><p class="eyebrow">{kicker}</p><h1>{title}</h1><p class="lead">{text}</p></section>'
    def page(route,title,text,body,index=True): render(lang,route,title,text,body,index)
    def feature_page(route, title, description, body, social):
        render(lang, route, title, description, body, lang in FEATURE_LOCALES,
               alternate_locales=FEATURE_LOCALES, social=social)
    def picker_text(english, czech):
        return t(english) if lang != 'cs' or translation(lang, english) else esc(czech)
    picker_title = t('Select language')
    page('/languages/', picker_title, picker_title,
         f'<div class="section language-picker-page" hx-ignore><h1>{picker_title}</h1>'
         + language_picker(LANGUAGE_CARDS, lang, lambda code: prefix_for(code) + '/', picker_text)
         + '</div>', False)
    def options(items):
        return '<div class="options">'+''.join(link(route,f'<span>{label}<small>{hint}</small></span><span aria-hidden="true">↗</span>','option') for route,label,hint in items)+'</div>'
    def step(route,title,items,back='/downloads/choose/'):
        text=t('Choose the hardware you will run UFLinux on.')
        body=intro(t('IMAGE SELECTOR'),title,text)+options(items)
        body+=f'<div class="step-footer">{link(back,t("← Back"),"text-link")}{link("/downloads/choose/",t("Start again"),"text-link")}{link("/downloads/#images",t("Browse all images"),"text-link")}</div>'
        page(route,title,text,body,False)
    release=esc(catalog['tag'])
    home=f"""<section class="hero">
<picture><source srcset="{a('ivy-720.avif')} 720w, {a('ivy-1440.avif')} 1440w, {a('ivy-1920.avif')} 1920w" sizes="100vw" type="image/avif"><img class="hero-image" src="{a('ivy.jpg')}" alt="" width="2560" height="1600" loading="eager" fetchpriority="high" decoding="async"></picture>
<div class="hero-content"><a class="release-pill" href="{pre}/downloads/"><span class="status-dot{' status-dot-github' if catalog_source=='github' else ''}" role="img" aria-label="{t('Release information from GitHub') if catalog_source=='github' else t('Saved release information')}" title="{t('Release information from GitHub') if catalog_source=='github' else t('Saved release information')}"></span>{release} <span> / </span>{t('Release downloads')} ↗</a>
<h1>{t('Less noise.<br>More Linux.')}</h1>
<p>{t('A minimal Alpine Linux desktop. Familiar on the surface. Refreshingly simple underneath.')}</p>
<div class="actions">{link('/downloads/choose/',t('Find your image')+' <span aria-hidden="true">↗</span>')}{link('/downloads/#images',t('Browse downloads'),'button secondary')}</div>
</div><div class="hero-bottom"><span>ALPINE LINUX / WAYLAND</span><span>{t('Made to feel at home.')} ↓</span></div></section>
<section class="section showcase-home">
<div><h2>{t('A desktop for everyday work')}</h2><p>{t('Find apps and files from the taskbar, arrange windows side by side, and get to Wi-Fi or sound without leaving your work.')}</p>
<div class="actions">{link('/features/', t('Explore features'))}{link('/desktop/', t('See the desktop'), 'button secondary')}</div></div>
{screenshot('start-menu', t('The Start menu and taskbar on the UFLinux desktop'), t('Start menu and pinned apps on the taskbar.'), a)}
</section>
<section class="section showcase-home-links"><h2>{t('Try UFLinux')}</h2><p>{t('Choose an image for a PC, a virtual machine, or one of the listed boards.')}</p>
<div class="actions">{link('/devices/', t('See supported devices'), 'button secondary')}{link('/downloads/choose/', t('Choose your image'))}</div></section>"""
    page('/',t('A minimal Alpine Linux desktop'),t('Discover UFLinux, a minimal Alpine Linux desktop. Download images for PCs, virtual machines and selected boards.'),home)
    content_language = lang if lang in FEATURE_LOCALES else 'en'
    build_showcase(
        lambda en: localized(content_language, en),
        lambda en: translation(content_language, en), a, feature_page, pre,
        docs, lang, LOCALES[content_language],
    )
    def asset_card(item, heading='h3'):
        name=esc(item['name']); size=f"{item['size']/1024**3:.2f} GiB"
        key=item['key']; label=TARGETS[key][0] if key in TARGETS else (key or name)
        experimental=key in ('qcs6490','spacemit-k1')
        checksum=next((x for x in catalog['assets'] if x['name']==item['name']+'.sha256'),None)
        if name.endswith('.iso'): checksum=next((x for x in catalog['assets'] if x['name']=='SHA256SUMS'),None)
        return f'<article class="download-row"><div><{heading}>{esc(label)}</{heading}><p class="filename">{name}</p><small>{size} · {"ISO" if name.endswith(".iso") else "IMG · Zstandard"}{(" · "+t("Experimental")) if experimental else ""}</small></div><div class="download-actions"><a class="button compact" href="{esc(item["url"])}" hx-boost="false">{t("Download")} ↓</a>'+ (f'<a href="{esc(checksum["url"])}" hx-boost="false">SHA-256 ↗</a>' if checksum else '')+'</div></article>'
    images=[x for x in catalog['assets'] if x['name'].endswith(('.iso','.img.zst'))]
    images.sort(key=lambda item: item['key'] != 'x86_64')
    download=intro(t('DOWNLOAD UFLINUX'),t('Your hardware. Your Linux.'),t('Find the right image, or go straight to the complete list.'))
    download+=f'<div class="wizard-banner"><div><p class="eyebrow">{t("A LITTLE GUIDANCE")}</p><h2>{t("Not sure where to start?")}</h2><p>{t("Choose your hardware to see available images.")}</p></div>{link("/downloads/choose/",t("Find my image")+" ↗")}</div>'
    download+=f'<section class="section" id="images"><div class="list-heading"><h2>{t("All images")}</h2><a href="{esc(catalog["url"])}" hx-boost="false">{release} · {t("Release notes")} ↗</a></div>'
    for suffix,title in [('.iso',t('Live / installer ISOs')),('.img.zst',t('Installed PC, board & VM images'))]:
        # Group titles are h2 so the h3 cards under them do not skip a level.
        download+=f'<h2 class="group-title">{title}</h2>'+''.join(asset_card(x) for x in images if x['name'].endswith(suffix))
    download+=f'<p class="note">{t("The current build matrix checks x86_64 ISOs in BIOS and UEFI and uses architecture-specific boot and installation tests for the other ISOs. Device images have separate validation coverage.")} <a href="{docs}reference/architectures/" hx-boost="false">{t("Architecture and boot coverage")} ↗</a></p><div class="actions">{link("/guide/",t("Verification & installation guide"),"text-link")}<a href="{REPO}/releases" hx-boost="false">{t("Older releases")} ↗</a></div></section>'
    page('/downloads/',t('Downloads'),t('Download UFLinux ISO and disk images. Choose by architecture and device, with checksum links and an image selection wizard.'),download)
    step('/downloads/choose/',t('Where will you run it?'),[
        ('/downloads/choose/pc/',t('PC or laptop'),'Intel / AMD'),
        ('/downloads/choose/vm/',t('Virtual machine'),'QEMU / KVM / UEFI'),
        ('/downloads/choose/board/',t('Single-board computer'),'Raspberry Pi / QCS6490 / SpacemiT'),
        ('/downloads/choose/other/',t('Other hardware / I’m not sure'),t('Architecture help'))],'/downloads/')
    result=lambda key:'/downloads/image/'+key+'/'
    step('/downloads/choose/pc/',t('Which processor does it use?'),[('/downloads/choose/pc/x86_64/','Intel / AMD · 64-bit',t('Most modern PCs and laptops')),('/downloads/choose/other/',t('I’m not sure'),t('How to check your architecture'))])
    step('/downloads/choose/pc/x86_64/',t('How would you like to start?'),[(result('x86_64'),t('Live desktop / installer'),'ISO'),(result('pc-xfs'),t('Installed disk · XFS'),t('XFS on thin LVM'))],'/downloads/choose/pc/')
    step('/downloads/choose/vm/',t('Which guest architecture?'),[('/downloads/choose/vm/'+arch+'/',label,t('Match the guest configuration, not the browser')) for arch,label in [('x86_64','Intel / AMD · x86_64'),('aarch64','ARM64 · aarch64')]])
    for arch in ('x86_64','aarch64'):
        step('/downloads/choose/vm/'+arch+'/',t('How would you like to start?'),[(result(arch),t('Live desktop / installer'),'ISO'),(result('vm-'+arch),t('Installed virtual disk'),'IMG · Zstandard · UEFI')],'/downloads/choose/vm/')
    step('/downloads/choose/board/',t('Which board do you have?'),[(result(key),label,t('Experimental') if key!='rpi' else 'ARM64') for key,(label,_) in TARGETS.items() if not key.startswith(('vm-','pc-'))]+[('/downloads/choose/other/',t('Another board / I’m not sure'),t('Check firmware requirements first'))])
    step('/downloads/choose/other/',t('Check the target architecture.'),[(result(arch),arch,t('Generic ISO · compatible firmware required')) for arch in ARCHES])
    # Add concrete help to the architecture selection document.
    helpfile=OUT/(pre+'/downloads/choose/other/').lstrip('/')/'index.html'
    helptext=t('On Linux, run uname -m. On Windows, open Settings → System → About → System type. ARM and RISC-V boards need compatible firmware; a matching CPU is not enough. If uncertain, check the project hardware guide before downloading.')
    helpfile.write_text(helpfile.read_text().replace('<div class="options">',f'<p class="note">{helptext}</p><div class="options">',1))
    for key in (*ARCHES,*TARGETS):
        item=next((x for x in images if x['key']==key),None)
        label=TARGETS[key][0] if key in TARGETS else key
        if not item:
            title=t('Unavailable in this release')
            message=t('This release has no image for your selection.')
            body=intro(esc(label),title,message)
            body+=f'<div class="actions step-footer result-actions">{link("/downloads/#images",t("All images"))}{link("/downloads/choose/",t("Start again"),"text-link")}</div>'
            page(result(key),title+' · '+label,message,body,False)
            continue
        text=t('This image matches your selected device and architecture.')
        body=intro(t('YOUR MATCH'),esc(label),text)
        # The card sits directly under the page's h1 here, so its heading is the h2 the
        # download list gives its group titles.
        body+='<div class="result-panel">'+asset_card(item,'h2')+'</div>'
        body+=f'<p class="note">{t("Board images contain device-specific boot files. Generic ISOs require compatible firmware. Review the release documentation and verify the checksum before use.")}</p>'
        if key == 'qcs6490':
            body+=f'<p class="note">{t("Experimental image. The current Dragon Q6A boot chain still needs physical validation.")}</p>'
        elif key == 'spacemit-k1':
            body+=f'<p class="note">{t("Experimental image. Plan to use a serial console on SpacemiT K1.")}</p>'
        body+=f'<div class="actions step-footer result-actions">{link("/guide/",t("Read the setup guide"))}{link("/downloads/choose/",t("Start again"),"text-link")}{link("/downloads/#images",t("All images"),"text-link")}</div>'
        page(result(key),t('Recommended image')+' · '+label,text,body,False)
    guide=intro(t('GET STARTED'),t('A good first boot.'),t('Choose carefully. Verify your download. Follow the documentation for your device.'))
    cpu_examples=[
        ('x86_64',t('64-bit Intel and AMD PCs, such as Intel Core 2 Duo, Core i3/i5/i7/i9, AMD Athlon 64 and Ryzen.')),
        ('aarch64',t('64-bit Arm (ARM64), such as Cortex-A53, A55, A72 and A76.')),
    ]
    cpu_guide=f"""
        <h3>{t('CPU architecture examples')}</h3>
        <ul class="cpu-examples">{''.join(f'<li><strong>{arch}</strong> — {examples}</li>' for arch,examples in cpu_examples)}</ul>
        <p>{t('On Linux, <code>uname -m</code> reports the architecture of the running kernel. For Arm boards, check the boot firmware and use a board-specific image when available.')}</p>
    """
    for number,title,text,url in [
        ('01',t('Choose the right image'),t('Use a live ISO for a compatible computer or an installer VM. Use the dedicated installed disk image for a listed board or a UEFI VM.'),docs+'reference/architectures/'),
        ('02',t('Verify before writing'),t('Download SHA256SUMS for ISOs, or the .sha256 sidecar for disk images, from the same release. Check the entry for your download and verify its GitHub artifact attestation.'),docs+'reference/releases/'),
        ('03',t('Prepare your media'),t('Back up the target drive. Writing an image replaces its contents. Disk images must be decompressed from Zstandard first. Confirm the exact device and follow the release guide; Secure Boot signatures are not supplied.'),docs+'devices/'),
        ('04',t('Install and make it yours'),t('ISO installation and board-image first boot follow different procedures. Read the documentation for partition requirements, login details, account setup and updates.'),docs+'installing/')]:
        guide+=f'<article class="guide-step"><span class="feature-number">{number} /</span><div><h2>{title}</h2><p>{text}</p>{cpu_guide if number=="01" else ""}<a href="{esc(url)}" hx-boost="false">{t("Read documentation")} ↗</a></div></article>'
    page('/guide/',t('Getting started'),t('Verify your UFLinux download and follow the installation instructions for your device and release.'),guide)
    credits=intro(t('CREDITS'),t('Built on shared work.'),t('Thank you to the people behind the project and its artwork.'))
    credits+=f'<div class="prose"><p>Dark Ivy — Garrett LeSage / GNOME, <a href="https://creativecommons.org/licenses/by-sa/3.0/" hx-boost="false">CC BY-SA 3.0</a>. {t("The wallpaper also appears in screenshots of the UFLinux desktop. Wallpaper derivatives retain the same license.")} <a href="https://github.com/GNOME/gnome-backgrounds/tree/3.38.0" hx-boost="false">{t("Original source")} ↗</a></p><p>UFLinux logo — UFLinux project, GPL-3.0-only. {t("Leaf and stem merged into one continuous vector silhouette; original circular badge retained.")} <a href="{a("LOGO-LICENSE.txt")}" hx-boost="false">GPL-3.0</a> · <a href="{docs}developer/artwork-and-licenses/" hx-boost="false">{t("Source and attribution")}</a></p><p>Ubuntu — Canonical Ltd., <a href="{a("fonts/LICENSE.txt")}" hx-boost="false">Ubuntu Font Licence</a>.</p><p>Font Awesome Free 7.3.1 — <a href="https://fontawesome.com/license/free" hx-boost="false">SIL OFL 1.1 / MIT / CC BY 4.0</a>.</p><p>HTMX 4.0.1 — <a href="{a("vendor/LICENSE.txt")}" hx-boost="false">Zero-Clause BSD</a>.</p></div>'
    page('/credits/',t('Artwork and licenses'),t('Artwork attribution and licenses for the UFLinux website.'),credits)
# Publish the completed build only after minification succeeds.
dist=ROOT/'dist'
# Screenshots shown by both this site and the documentation site are kept in step by hand;
# compare the two copies so a re-encoded capture cannot leave one site showing the old one.
DOCS_SCREENSHOTS=ROOT.parent/'docs/public/screenshots'

def check_shared_screenshots():
    """Fail the build when a screenshot the docs site also publishes differs."""
    if not DOCS_SCREENSHOTS.is_dir(): return 0
    drift=[]
    checked=0
    for file in sorted((ROOT/'assets/screenshots').glob('*.avif')):
        shared=DOCS_SCREENSHOTS/file.name
        if not shared.is_file(): continue
        checked+=1
        if shared.read_bytes()!=file.read_bytes(): drift.append(file.name)
    if drift:
        sys.exit('Screenshots differ from '+str(DOCS_SCREENSHOTS)+': '+', '.join(drift)
                 +'\nThe two sites publish the same image; copy the new capture across.')
    return checked

def check_headings(root):
    """No page may skip a heading level, and every page opens with one h1."""
    bad=[]
    for file in sorted(root.rglob('*.html')):
        levels=[int(level) for level in re.findall(r'<h([1-6])[ >]', file.read_text())]
        if not levels or levels[0] != 1 or any(below-above>1 for above,below in zip(levels,levels[1:])):
            bad.append(f'{file.relative_to(root)} {levels[:4]}')
    if bad:
        sys.exit('Headings skip a level in '+str(len(bad))+' page(s): '+', '.join(bad[:6]))

def check_headers(text, paths):
    """Apply _headers the way Cloudflare Pages does and fail on a doubled Cache-Control.

    Pages honours every matching block in file order, joins a header it sees twice with a
    comma, and honours "! Header" as a detach of what earlier blocks added. Two max-age
    directives in one value make caches fall back to the first, so an immutable asset would
    quietly go back to revalidating on every view.
    """
    rules=[]
    for path,body in re.findall(r'^(/\S*)\n((?:[ \t]+\S.*\n?)+)',text,re.M):
        headers=[]
        for line in body.split('\n'):
            line=line.strip()
            if not line: continue
            if line.startswith('!'): headers.append(('detach',line[1:].strip()))
            else:
                name,value=line.split(':',1)
                headers.append(('set',(name.strip(),value.strip())))
        rules.append((path,headers))
    for path in paths:
        applied=[]
        for rule,headers in rules:
            if not re.fullmatch(re.escape(rule).replace('\\*','.*'), path): continue
            for kind,payload in headers:
                if kind=='detach': applied=[x for x in applied if x[0].lower()!=payload.lower()]
                else: applied.append(payload)
        values=[value for name,value in applied if name.lower()=='cache-control']
        joined=' | '.join(values)
        if len(values)!=1 or joined.count('max-age')!=1:
            sys.exit(f'_headers gives {path} {len(values)} Cache-Control values: {joined!r}')

with TemporaryDirectory(prefix='.build-',dir=ROOT) as directory:
    OUT=Path(directory)/'dist'
    shutil.copytree(ROOT/'assets',OUT/'assets',ignore=shutil.ignore_patterns(*FALLBACK_ICONS))
    for icon_file in FALLBACK_ICONS:
        shutil.copyfile(ROOT/'assets'/icon_file,OUT/icon_file)
    # Match the raster fallbacks' intrinsic dimensions for browser icon selection.
    ET.register_namespace('', 'http://www.w3.org/2000/svg')
    favicon=ET.parse(ROOT/'assets/logo.svg')
    favicon.getroot().attrib.update(width='32',height='32')
    favicon.write(OUT/'favicon.svg',encoding='utf-8')
    asset=asset_urls(OUT)
    for lang in LOCALES: build_language(lang)
    (OUT/'releases.json').write_text(json.dumps(catalog,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    (OUT/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+origin+p+'</loc></url>' for p in sitemap)+'</urlset>')
    (OUT/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+origin+'/sitemap.xml\n')
    # Every /assets/ URL carries a digest of its own bytes, so a rebuild cannot reuse a
    # name for different data and the browser may hold each file for a year. Documents and
    # the two generated JSON files at the site root keep the revalidate answer the broad
    # block sets; the narrower asset block detaches it first, because Pages would otherwise
    # join the two values and caches would read the first max-age.
    headers='\n'.join((
        '/*',
        '  X-Content-Type-Options: nosniff',
        '  Referrer-Policy: strict-origin-when-cross-origin',
        '  Permissions-Policy: camera=(), microphone=(), geolocation=()',
        '  Cache-Control: public, max-age=0, must-revalidate',
        '/assets/*',
        '  ! Cache-Control',
        '  Cache-Control: public, max-age=31536000, immutable',
        '',
    ))
    check_headers(headers,('/','/cs/downloads/','/404.html','/releases.json',
                          '/language-routes.json','/assets/style.css',
                          '/assets/screenshots/start-menu.avif'))
    (OUT/'_headers').write_text(headers)
    # nginx serves this one document for every missing path and without a locale, so choosing
    # its language is an Accept-Language decision at the server rather than a catalogue edit:
    # these strings stay out of po/ until that decision is taken. Until then the body is
    # source-language copy and the way into another language is the picker link. The page
    # carries noindex,follow and no canonical of its own.
    render('en','/404/','Page not found','This page could not be found.',
           '<section class="intro"><p class="eyebrow">404</p>'
           '<h1>A path less travelled.</h1><p>Page not found</p>'
           '<div class="actions"><a class="button" href="/">Home</a>'
           '<a href="/languages/">Select language</a></div></section>',False)
    errorfile=OUT/'404/index.html'
    shutil.move(errorfile,OUT/'404.html'); (OUT/'404').rmdir()
    check_headings(OUT)
    shared=check_shared_screenshots()
    subprocess.run(['node',str(ROOT/'scripts/language-routes.mjs'),str(OUT)],check=True)
    subprocess.run(['node',str(ROOT/'scripts/minify.mjs'),str(OUT)],check=True)
    if dist.exists(): shutil.rmtree(dist)
    OUT.rename(dist)
print(f'Built {len(list(dist.rglob("*.html")))} pages in {dist}'
      + (f' ({shared} screenshots checked against the docs site)' if shared else ''))
