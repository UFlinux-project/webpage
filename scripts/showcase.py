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


def screenshot_name(name, language):
    localized_name = name.replace('-', '-cs-', 1)
    if language == 'cs' and localized_name in SCREENSHOTS:
        return localized_name
    return name


def screenshot(name, alt, caption, asset, *, priority=False, language='en', attributes=''):
    name = screenshot_name(name, language)
    width, height = SCREENSHOTS[name]
    full = asset(f'screenshots/{name}.avif')
    loading = 'fetchpriority="high"' if priority else 'loading="lazy" decoding="async"'
    return (
        f'<figure class="showcase-shot"{attributes}><a href="{full}" hx-boost="false">'
        f'<img src="{full}" width="{width}" height="{height}" alt="{alt}" {loading}></a>'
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
            Figure('start-menu', t('The Start menu and taskbar on the UFLinux desktop'), t('Start menu and pinned apps on the taskbar.')),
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
            t('Organize files, install and update software, and explore the UFLinux desktop apps.'),
            t('Browse the web Store'), store,
            Figure('software-discover', t('UFLinux Software showing the Discover page and application categories'), t('Discover in UFLinux Software. Catalog availability depends on your sources and architecture.')),
            (
                Section(t('Organize files in one window'),
                    t('Browse with tabs, split panes, or Miller columns. Open local drives and connect to a network share from Files.'),
                    t('Explore UFLinux Files'), prefix + '/apps/files/',
                    Figure('files-home', t('UFLinux Files with the Home folder, sidebar, and view controls'), t('Files puts folders, drives, and search within reach.'))),
                Section(t('See where an app comes from'),
                    t('UFLinux Software brings configured APK repositories and Flatpak remotes into one catalog. Select an available source on an app page and check for updates under Manage.'),
                    t('Explore UFLinux Software'), prefix + '/apps/software/',
                    Figure('software-updates', f"{t('UFLinux Software')} — {t('Manage updates')}", t('Manage shows current and available versions alongside download sizes.'))),
                Section(t('Ready for browsing and email'),
                    t('UFLinux Web Browser pairs Firefox ESR with uBlock Origin and HTTPS-Only Mode. Hylki handles email, while Text Editor, Papers, and Loupe cover text, PDFs, and images.'),
                    t('Explore UFLinux Web Browser'), prefix + '/apps/web-browser/',
                    Figure('web-browser', t('The UFLinux Web Browser in its default dark appearance'), t('The UFLinux Web Browser uses a compact toolbar and horizontal tabs.'))),
                Section(t('Get to know your computer'),
                    t('Find processor, graphics, and storage details in System Information. Use Mission Center to see which apps are using CPU or memory in real time.'),
                    t('System Information guide'), docs + 'desktop/system-information/'),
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
                    t('Open System Information to inspect the processor, graphics, storage, and operating system. Mission Center shows live resource use and running processes.'),
                    t('System Information guide'), docs + 'desktop/system-information/'),
            )),
        Feature('apps/files', t('UFLinux Files'),
            t('Move between local folders, USB drives, and network shares in a file manager with split views, previews, and archive tools.'),
            t('Read the Files guide'), docs + 'desktop/files/',
            Figure('files-home', t('UFLinux Files with the Home folder, sidebar, and view controls'), t('Files puts folders, drives, and search within reach.')),
            (
                Section(t('Keep source and destination side by side'),
                    t('Pair two tabs with F3 to sort photos, move downloads, or copy files to a drive in one window. Use Miller columns to follow a folder hierarchy without losing sight of its parent.'),
                    t('Browse and find files'), docs + 'desktop/files/' + ('#procházení-a-hledání-souborů' if lang == 'cs' else '#browse-and-find-files'),
                    Figure('files-context', t('The Files context menu with actions for a selected folder'), t('Open a folder in another tab, the other pane, or a terminal from its context menu.'))),
                Section(t('Open a shared folder from Files'),
                    t('Connect to SMB, NFS, SFTP, WebDAV, or FTP shares and reconnect from the Network view. USB drives appear in the sidebar with unmount and eject controls.'),
                    t('Connect drives and shares'), docs + 'desktop/files/' + ('#disky-a-síťová-sdílení' if lang == 'cs' else '#drives-and-network-shares'),
                    Figure('files-connect', t('The Connect to Server dialog with address and login fields'), t('Select the server type before entering the address.'))),
                Section(t('Preview files and work inside archives'),
                    t('Preview a selected file with Space, bookmark folders you visit often, and star individual files. Browse ZIP, TAR, and 7z archives as folders and extract them from Files.'),
                    t('Preview and organize files'), docs + 'desktop/files/'),
            )),
        Feature('apps/software', t('UFLinux Software'),
            t('Find apps, pick an APK or Flatpak source where available, and see what will change before you update.'),
            t('Browse the web Store'), store,
            Figure('software-discover', t('UFLinux Software showing the Discover page and application categories'), t('Discover in UFLinux Software. Catalog availability depends on your sources and architecture.')),
            (
                Section(t('Choose a source on the app page'),
                    t('Offers for the same app can appear together on one page. See the repository or Flatpak remote, select the offer you want, and keep a preferred source for that app.'),
                    t('Find and install an app'), docs + 'desktop/software/' + ('#vyhledání-a-instalace-aplikace' if lang == 'cs' else '#find-and-install-an-app')),
                Section(t('Check versions and download sizes'),
                    t('Manage shows installed software and available updates. Review versions and sizes, update individually or together, and follow progress in Tasks.'),
                    t('Manage updates'), docs + 'desktop/software/' + ('#aktualizace' if lang == 'cs' else '#updates'),
                    Figure('software-updates', f"{t('UFLinux Software')} — {t('Manage updates')}", t('Manage shows current and available versions alongside download sizes.'))),
                Section(t('Browse cached listings when a source is offline'),
                    t('Software keeps the last catalog it downloaded from each source. If a repository cannot refresh, you can still browse its cached listings and see the refresh status.'),
                    t('Read the Software centre guide'), docs + 'desktop/software/'),
            )),
        Feature('apps/web-browser', t('UFLinux Web Browser'),
            t('Browse with a Firefox ESR foundation, uBlock Origin, and privacy settings configured out of the box.'),
            t('Read the browser guide'), docs + 'desktop/web-browser/',
            Figure('web-browser', t('The UFLinux Web Browser in its default dark appearance'), t('The UFLinux Web Browser uses a compact toolbar and horizontal tabs.')),
            (
                Section(t('Start with fewer distractions'),
                    t('uBlock Origin is included. HTTPS-Only Mode tries a secure connection first and prompts you before opening a site that only supports HTTP.'),
                    t('Read the browser guide'), docs + 'desktop/web-browser/'),
                Section(t('Match video formats to your hardware'),
                    t('The codec filter limits the video formats advertised to sites based on available hardware decoding. Supported sites can select a format the machine can decode in hardware.'),
                    t('Learn about browser extensions'), docs + 'desktop/web-browser/'),
            )),
    )


def showcase_labels(t):
    return (
        t('Explore UFLinux features'),
        t('See the UFLinux desktop, apps, screen capture, Remote Desktop, hardware options, and Alpine Linux foundation.'),
        t('Choose your image'),
        t('All features'),
        t('Apps and software'),
    )


def feature_details(t, docs):
    return {
        'desktop': (
            Section(
                t('Graphics and themes in development builds'),
                t('Development builds use a Mutter-based compositor, with per-app GPU selection, HDR on supported displays, and editable desktop colour themes. The v0.3.4 images shown here use Pila.'),
                t('Check image compatibility'),
                docs + 'reference/releases/'),
            Section(
                t('Search from the taskbar'),
                t('Press Super+S or click Search to find apps and files in the same index used by Files. Filter results to apps or files, and use the arrow keys to see details before opening a result.'),
                t('Use Start and taskbar Search'), docs + 'desktop/start-menu/',
                Figure('taskbar-search', t('Taskbar Search showing matching apps and a file'),
                       t('Search lists matching apps above files and shows actions for the selected result.'))),
            Section(
                t('Work across virtual desktops'),
                t('Switch from a single desktop to dynamic desktops in Settings → Desktop. Open Overview with Super+Tab and drag windows between desktops. Pila keeps one empty desktop ready in dynamic mode.'),
                t('Configure the desktop'), docs + 'desktop/settings/',
                Figure('desktop-overview', t('Overview showing Files and Settings on one desktop and an empty desktop beside it'),
                       t('Overview shows open windows and desktop thumbnails. Drag a window onto a thumbnail to move it.'))),
            Section(
                t('Choose your desktop controls'),
                t('Choose a search box or icon, show or hide Overview, and pick which running apps appear on the taskbar.'),
                t('Configure the desktop'), docs + 'desktop/settings/',
                Figure('settings-desktop', t('Desktop settings with taskbar, file search, and virtual desktop controls'),
                       t('Choose which taskbar controls to display and how virtual desktops are managed.'))),
            Section(
                t('Use the desktop in your language'),
                t('Choose your display language, regional formats, and keyboard layout in Settings. Start shows the translated names and descriptions of bundled apps when available.'),
                t('Set your language and region'), docs + 'desktop/language-and-region/'),
            Section(
                t('Arrange shortcuts on your desktop and taskbar'),
                t('Drag an app from Start or Files to create a desktop shortcut, or drop it between taskbar launchers to pin it. Select several desktop icons to move them together.'),
                t('Arrange and pin apps'), docs + 'desktop/start-menu/',
                Figure('desktop-icon-group', t('Three selected icons on the UFLinux desktop'),
                       t('Select several desktop icons to move them together.'))),
        ),
        'screen-capture': (Section(
            t('Recording in development builds'),
            t('Development builds can record a window, display, or area through PipeWire. The software rendering path can encode H.264 in software.'),
            t('Read the screen capture guide'), docs + 'desktop/screen-capture/'),),
        'remote-desktop': (Section(
            t('Remote sessions in development builds'),
            t('The Mutter-based desktop uses PipeWire for remote video and a private session for each sign-in. Moonlight is enabled separately and keeps a disconnected desktop available to the same paired client for five minutes.'),
            t('Read the Remote Desktop guide'), docs + 'desktop/remote-desktop/'),),
        'devices': (Section(
            t('Set up a preinstalled computer'),
            t('UFLinux Setup opens on device images and computers prepared with OEM installation. The owner chooses their language, tests the keyboard, and creates an account. Setup can finish offline.'),
            t('Read the first-boot guide'), docs + 'first-boot/',
            Figure('oobe-welcome', t('The UFLinux Setup welcome screen with the display language selector'),
                   t('Choose a display language on first boot.'))),
            Section(
                t('Connect during installation or first boot'),
                t('Both setup flows use the Network controls from Settings, including hidden Wi-Fi, manual addressing, and WireGuard. Personal installations retain saved connections, while the owner configures networking on first boot after OEM installation.'),
                t('Read the installation guide'), docs + 'installing/'),),
        'system': (Section(
            t('Get system packages and apps from one repository'),
            t('UFLinux publishes applications, system packages, GPU drivers, and kernels in one signed APKv3 repository. Check the upgrade guide before moving an existing installation to it.'),
            t('Read the upgrade guide'), docs + 'updating/'),),
        'apps/software': (Section(
            t('Check for updates in the live session'),
            t('Open Software and choose Refresh to check the sources manually while you are trying UFLinux. Automatic checks resume on an installed system when enabled in Preferences.'),
            t('Read about software updates'), docs + 'desktop/software/'),),
        'apps/files': (Section(
            t('See more in the file list'),
            t('Use View and sort to resize icons independently in the grid, list, and columns. Local files can show video frames, PDF first pages, or embedded album art. Press Space for a preview or right-click a local item to create a desktop shortcut.'),
            t('Read the Files guide'), docs + 'desktop/files/',
            Figure('files-preview', t('UFLinux Files showing a photo in the preview pane beside its folder'),
                   t('Select a file and press Space to open the preview.'))),
            Section(
                t('Open installed apps from Files'),
                t('Choose Applications in the sidebar to browse and launch installed apps. Drag an app to the desktop or taskbar to keep it within reach.'),
                t('Read the Files guide'), docs + 'desktop/files/',
                Figure('files-applications', t('The Applications page in UFLinux Files showing installed apps'),
                       t('Choose Applications in the sidebar to browse installed apps.'))),),
        'apps/web-browser': (Section(
            t('Adjust the browser toolbar'),
            t('The default horizontal layout keeps the sidebar button hidden. Enable it from about:config with the browser.uflinux.showSidebarButton preference.'),
            t('Read the browser guide'), docs + 'desktop/web-browser/'),),
    }


def showcase_detail_messages():
    messages = set()

    def collect(message):
        messages.add(message)
        return message

    feature_details(collect, '')
    return messages


def showcase_messages():
    messages = set()

    def collect(message):
        messages.add(message)
        return message

    feature_content(collect, '', '', 'en')
    showcase_labels(collect)
    return messages


def build_showcase(t, has_translation, asset, render, prefix, docs, lang, content_locale):
    features = feature_content(t, docs, prefix, lang)
    english_details = feature_details(lambda message: message, docs)
    localized_details = feature_details(t, docs)
    language = content_locale['tag']
    hub_title, hub_description, choose_image, all_features, all_apps = showcase_labels(t)
    hub_url = prefix + '/features/'

    def action(href, label, style='button'):
        external = ' hx-boost="false"' if href.startswith('https://') else ''
        return f'<a class="{style}" href="{href}"{external}>{label}</a>'

    def lead(title, description, figure, button):
        return (
            f'<section class="section showcase-intro"><div><h1>{title}</h1>'
            f'<p class="lead">{description}</p><div class="actions">{button}</div></div>'
            f'{screenshot(*figure, asset, priority=True, language=language)}</section>'
        )

    def frame(body):
        return f'<div class="showcase" lang="{content_locale["tag"]}" dir="{content_locale["dir"]}">{body}</div>'

    def detail_section(section, attributes='', figure_attributes=''):
        layout = ' showcase-detail' if section.figure else ''
        return (
            f'<section class="section showcase-section{layout}"{attributes}><div><h2>{section.title}</h2>'
            f'<p>{section.text}</p>{action(section.href, section.label, "showcase-link")}</div>'
            f'{screenshot(*section.figure, asset, language=language, attributes=figure_attributes) if section.figure else ""}</section>'
        )

    cards = ''.join(
        f'<a class="showcase-card" href="{prefix}/{feature.slug}/"><h2>{feature.title}</h2>'
        f'<p>{feature.description}</p></a>' for feature in features if '/' not in feature.slug
    )
    main_figure = features[0].lead
    body = lead(hub_title, hub_description, main_figure,
                action(prefix + '/downloads/choose/', choose_image))
    body += f'<div class="section showcase-cards">{cards}</div>'
    render('/features/', hub_title, hub_description, frame(body),
           ('screenshots/start-menu-social.jpg', main_figure.alt))

    for feature in features:
        buttons = action(feature.href, feature.label)
        parent_url, parent_label = (prefix + '/apps/', all_apps) if feature.slug.startswith('apps/') else (hub_url, all_features)
        buttons += action(parent_url, parent_label, 'button secondary')
        body = lead(feature.title, feature.description, feature.lead, buttons)
        body += ''.join(detail_section(section) for section in feature.sections)
        for detail, localized in zip(english_details.get(feature.slug, ()),
                                     localized_details.get(feature.slug, ())):
            messages = (detail.title, detail.text, detail.label)
            if language == 'en' or all(has_translation(message) for message in messages):
                if detail.figure and language != 'en' and not all(
                    has_translation(message) for message in (detail.figure.alt, detail.figure.caption)
                ):
                    body += detail_section(localized._replace(figure=detail.figure), figure_attributes=' lang="en" dir="ltr"')
                else:
                    body += detail_section(localized)
            else:
                body += detail_section(detail, ' lang="en" dir="ltr"')
        body += (
            f'<div class="section showcase-next actions">'
            f'{action(prefix + "/downloads/choose/", choose_image)}'
            f'{action(hub_url, all_features, "button secondary")}</div>'
        )
        render(f'/{feature.slug}/', feature.title, feature.description, frame(body),
               (f'screenshots/{screenshot_name(feature.lead.name, language)}-social.jpg', feature.lead.alt))
