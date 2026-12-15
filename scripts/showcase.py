"""Static, screenshot-led feature pages."""
import json
from pathlib import Path
from typing import NamedTuple

SCREENSHOTS = json.loads(
    (Path(__file__).resolve().parents[1] / 'assets/screenshots/dimensions.json').read_text()
)


class Figure(NamedTuple):
    name: str
    alt: str
    caption: str


class Section(NamedTuple):
    title: str
    text: str
    label: str
    href: str
    figure: Figure | None = None


class Feature(NamedTuple):
    slug: str
    title: str
    description: str
    label: str
    href: str
    lead: Figure
    sections: tuple[Section, ...]


def screenshot(name, alt, caption, asset, *, priority=False):
    width, height = SCREENSHOTS[name]
    full = asset(f'screenshots/{name}.avif')
    small = asset(f'screenshots/{name}-640.avif')
    sizes = '(max-width: 700px) calc(100vw - 48px), (max-width: 1280px) 57vw, 680px'
    loading = 'fetchpriority="high"' if priority else 'loading="lazy" decoding="async"'
    return (
        f'<figure class="showcase-shot"><a href="{full}" hx-boost="false">'
        f'<img src="{full}" srcset="{small} 640w, {full} {width}w" sizes="{sizes}"'
        f' width="{width}" height="{height}" alt="{alt}" {loading}></a>'
        f'<figcaption>{caption}</figcaption></figure>'
    )


def feature_content(t, docs, prefix, lang):
    cs_path = '/cs/' if lang == 'cs' else '/'
    store = 'https://store.uflinux.org' + cs_path
    packages = 'https://pkgs.uflinux.org' + cs_path
    return (
        Feature('desktop', t('The UFLinux desktop'),
            t('Find apps, manage windows, and change everyday settings from a familiar taskbar on the Pila Wayland desktop.'),
            t('Read the desktop guide'), docs + 'desktop/overview/',
            Figure('start-menu', t('The Start menu and taskbar on the UFLinux desktop'), t('Start menu and pinned apps in a development build.')),
            (
                Section(t('Keep two windows in view'),
                    t('Snap a window to a layout by dragging it to the top of the display or pressing Super+Z. Choose a preset or design your own layout, then adjust the gaps between windows.'),
                    t('Window tiling and displays'), docs + 'desktop/settings/',
                    Figure('window-tiling', t('The Pila tiling chooser with a highlighted window position'), t('Pila previews the window position before you drop it.'))),
                Section(t('Change settings from the taskbar'),
                    t('Open Network, Bluetooth, Sound, or Power from the panel. Arrange monitors and adjust their scale in Settings. Appearance controls the dark and light styles and lets you choose a background.'),
                    t('Use quick settings'), docs + 'desktop/quick-settings/',
                    Figure('quick-network', t('The UFLinux taskbar with the Network menu open'), t('The Network menu shows connection controls and a shortcut to Settings.'))),
                Section(t('Find and preview open apps'),
                    t('Search from Start, pin the apps you use most, and hover over a taskbar button to preview its windows. The clock opens a calendar and notification centre.'),
                    t('Start menu and taskbar'), docs + 'desktop/start-menu/'),
            )),
        Feature('apps', t('Apps and software'),
            t('Browse and update software, work with local files and network shares, and discover the apps included in current UFLinux builds.'),
            t('Browse the web Store'), store,
            Figure('software-discover', t('UFLinux Software showing the Discover page and application categories'), t('Discover in UFLinux Software. Catalog availability depends on your sources and architecture.')),
            (
                Section(t('Organize files in one window'),
                    t('Browse with tabs, split panes, or Miller columns. Open local drives and connect to a network share from Files.'),
                    t('UFLinux Files guide'), docs + 'desktop/files/',
                    Figure('files-home', t('UFLinux Files with the Home folder, sidebar, and view controls'), t('Files puts folders, drives, and search within reach.'))),
                Section(t('See where an app comes from'),
                    t('UFLinux Software brings configured APK repositories and Flatpak remotes into one catalog. Select an available source on an app page and check for updates under Manage.'),
                    t('Software centre guide'), docs + 'desktop/software/',
                    Figure('software-updates', t('UFLinux Software showing two example application updates'), t('Manage shows current and available versions alongside download sizes.'))),
                Section(t('Ready for browsing and email'),
                    t('Current builds include the Firefox ESR-based UFLinux Web Browser with uBlock Origin and Hylki for email. Text Editor, Papers, and Loupe cover common document and image tasks.'),
                    t('UFLinux Web Browser guide'), docs + 'desktop/web-browser/',
                    Figure('web-browser', t('The UFLinux Web Browser in its default dark appearance'), t('The UFLinux Web Browser uses a compact toolbar and horizontal tabs.'))),
            )),
        Feature('screen-capture', t('Screenshots and screen recording'),
            t('Capture a screen, window, or region from the desktop and record video on hardware with a supported encoder.'),
            t('Read the screen capture guide'), docs + 'desktop/screen-capture/',
            Figure('capture-overlay', t('UFLinux Screen Capture overlay with screen, window, and area controls'), t('Print Screen opens the capture overlay.')),
            (
                Section(t('Take a screenshot without leaving the desktop'),
                    t('Choose Screen, Window, or Area in the overlay. Set a delay if you need to open a menu first. The tool can save to a folder and copy the screenshot to the clipboard.'),
                    t('Choose screenshot options'), docs + 'desktop/screen-capture/'),
                Section(t('Record a walkthrough'),
                    t('Record the display or a selected area, then use the taskbar timer to stop or pause. Settings shows whether the recording backend is available and lets you choose audio and quality.'),
                    t('Check recording requirements'), docs + 'desktop/screen-capture/'),
            )),
        Feature('remote-desktop', t('Remote Desktop'),
            t('Connect to your UFLinux machine from an RDP client or browser. Each signed-in user gets a private desktop session.'),
            t('Read the Remote Desktop guide'), docs + 'desktop/remote-desktop/',
            Figure('remote-settings', t('Remote Desktop configuration in UFLinux Settings'), t('Remote Desktop is off on a fresh install and can be enabled in Settings.')),
            (
                Section(t('Start a private session'),
                    t('The Remote Desktop service starts a separate Pila session for each user. Use a native RDP client or the optional browser client to open it from another device.'),
                    t('Connect to a session'), docs + 'desktop/remote-desktop/'),
                Section(t('Choose who can connect'),
                    t('In Settings, choose which users or groups can sign in. Set session limits, switch the browser client on or off, and choose codecs for your setup.'),
                    t('Review the configuration'), docs + 'desktop/remote-desktop/'),
            )),
        Feature('devices', t('PCs, virtual machines, and boards'),
            t('Try a live desktop, install on a PC, or start with a prebuilt image for a virtual machine or a listed board.'),
            t('Choose your image'), prefix + '/downloads/choose/',
            Figure('installer-welcome', t('The UFLinux graphical installer welcome screen'), t('The graphical installer guides you through setup from the live session.')),
            (
                Section(t('Try the live desktop on a PC'),
                    t('Boot a compatible ISO to try the desktop before choosing a disk. The installer lets you set the language, keyboard, account, and optional software groups before reviewing the changes.'),
                    t('Read the installation guide'), docs + 'installing/'),
                Section(t('Pick a prebuilt image'),
                    t('Look for prebuilt images for PCs, UEFI virtual machines, and Raspberry Pi 3–5 in the release downloads. Dragon Q6A-class and SpacemiT K1 board images are experimental. Check the device guide and available assets for your release.'),
                    t('Compare device images'), docs + 'devices/'),
            )),
        Feature('system', t('The system underneath'),
            t('See how UFLinux builds on Alpine Linux, manages software, and adapts memory and power settings to your machine.'),
            t('Browse published packages'), packages,
            Figure('system-information', t('UFLinux System Information showing the hardware overview'), t('System Information shows an overview of the current machine.')),
            (
                Section(t('Alpine Linux, OpenRC, and APK'),
                    t('UFLinux uses Alpine Linux, OpenRC services, and APK for the base system. The project publishes signed system and application packages, with graphical updates available through UFLinux Software.'),
                    t('Read about updates and packages'), docs + 'updating/'),
                Section(t('Manage memory and power'),
                    t('Installed systems use compressed swap based on available RAM. Supported machines offer power profiles for quieter operation, balanced use, or performance.'),
                    t('Read about memory compression'), docs + 'reference/memory-compression/'),
                Section(t('See what the machine is doing'),
                    t('Open System Information to inspect the processor, graphics, storage, and operating system. Mission Center shows live resource use and running processes in current builds.'),
                    t('System Information guide'), docs + 'desktop/system-information/'),
            )),
    )


def showcase_labels(t):
    return (
        t('Development previews are shown throughout. Check what ships in the release you download.'),
        t('Release and development builds'),
        t('Explore UFLinux features'),
        t('See the UFLinux desktop, apps, screen capture, Remote Desktop, hardware options, and Alpine Linux foundation.'),
        t('Choose your image'),
        t('All features'),
    )


def showcase_messages():
    messages = set()

    def collect(message):
        messages.add(message)
        return message

    feature_content(collect, '', '', 'en')
    showcase_labels(collect)
    return messages


def build_showcase(t, asset, render, prefix, docs, lang, content_locale):
    features = feature_content(t, docs, prefix, lang)
    version_note, version_link, hub_title, hub_description, choose_image, all_features = showcase_labels(t)
    hub_url = prefix + '/features/'

    def action(href, label, style='button'):
        external = ' hx-boost="false"' if href.startswith('https://') else ''
        return f'<a class="{style}" href="{href}"{external}>{label}</a>'

    def lead(title, description, figure, button):
        return (
            f'<section class="section showcase-intro"><div><h1>{title}</h1>'
            f'<p class="lead">{description}</p><div class="actions">{button}</div></div>'
            f'{screenshot(*figure, asset, priority=True)}</section>'
        )

    def frame(body):
        return f'<div class="showcase" lang="{content_locale["tag"]}" dir="{content_locale["dir"]}">{body}</div>'

    def release_note():
        url = docs + 'reference/releases/'
        return (
            f'<p class="section showcase-release">{version_note} '
            f'{action(url, version_link, "showcase-link")}</p>'
        )

    cards = ''.join(
        f'<a class="showcase-card" href="{prefix}/{feature.slug}/"><h2>{feature.title}</h2>'
        f'<p>{feature.description}</p></a>' for feature in features
    )
    main_figure = features[0].lead
    body = lead(hub_title, hub_description, main_figure,
                action(prefix + '/downloads/choose/', choose_image))
    body += release_note() + f'<div class="section showcase-cards">{cards}</div>'
    render('/features/', hub_title, hub_description, frame(body),
           ('screenshots/start-menu-social.jpg', main_figure.alt))

    for feature in features:
        buttons = action(feature.href, feature.label)
        buttons += action(hub_url, all_features, 'button secondary')
        body = lead(feature.title, feature.description, feature.lead, buttons) + release_note()
        for section in feature.sections:
            layout = ' showcase-detail' if section.figure else ''
            body += (
                f'<section class="section showcase-section{layout}"><div><h2>{section.title}</h2>'
                f'<p>{section.text}</p>{action(section.href, section.label, "showcase-link")}</div>'
                f'{screenshot(*section.figure, asset) if section.figure else ""}</section>'
            )
        body += (
            f'<div class="section showcase-next actions">'
            f'{action(prefix + "/downloads/choose/", choose_image)}'
            f'{action(hub_url, all_features, "button secondary")}</div>'
        )
        render(f'/{feature.slug}/', feature.title, feature.description, frame(body),
               (f'screenshots/{feature.lead.name}-social.jpg', feature.lead.alt))
