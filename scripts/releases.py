"""Shared, deterministic GitHub release normalization."""
import json, os, re, sys, urllib.request, urllib.error
from pathlib import Path
API = 'https://api.github.com/repos/UFlinux-project/uflinux/releases/latest'
REPO = 'https://github.com/UFlinux-project/uflinux'
ARCHES = ('x86_64','aarch64','ppc64le','riscv64')
TARGETS = {'pc-xfs':('PC · XFS','x86_64'), 'rpi':('Raspberry Pi 3 / 4 / 5','aarch64'), 'qcs6490':('Dragon Q6A / QCS6490','aarch64'), 'spacemit-k1':('SpacemiT K1 / Orange Pi RV2','riscv64'), 'vm-x86_64':('VM · Intel / AMD','x86_64'), 'vm-aarch64':('VM · ARM64','aarch64')}
def fetch(url):
    headers={'User-Agent':'UFlinux-website','Accept':'application/vnd.github+json'}
    if os.getenv('GITHUB_TOKEN') and url.startswith('https://api.github.com/'):
        headers['Authorization']='Bearer '+os.environ['GITHUB_TOKEN']
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=30) as r:
        return json.load(r)
R2 = 'https://download2.uflinux.org'
DOWNLOAD = 'https://download.uflinux.org'


def image_names(tag):
    base = 'uflinux-' + tag.removeprefix('v') + '-'
    names = {base + arch + '.iso': arch for arch in ARCHES}
    for target, (_, arch) in TARGETS.items():
        device = 'vm' if target.startswith('vm-') else target
        names[f'{base}{device}-{arch}.img.zst'] = target
    return names


def normalize(raw, *, snapshot=False):
    if raw.get('draft') or raw.get('prerelease') or not raw.get('tag_name'):
        raise ValueError('Expected a published stable release')
    tag = raw['tag_name']
    names = image_names(tag)
    version = re.escape(tag.removeprefix('v'))
    retired = re.compile(r'uflinux-'+version+r'-(?:.+-)?(?:x86|armv7)\.(?:iso|img\.zst)(?:\.sha256)?')
    assets = {}

    def add_download(name, size, digest, url=None, provider='nginx'):
        if name == f'uflinux-{tag[1:]}-pc-f2fs-x86_64.img.zst': return
        if provider not in ('nginx', 'r2') or (provider == 'r2' and names.get(name) != 'x86_64'):
            raise ValueError('Unexpected image provider')
        host = R2 if provider == 'r2' else DOWNLOAD
        expected = f'{host}/{tag}/{name}'
        if (not re.fullmatch(r'v\d+\.\d+\.\d+(?:_(?:alpha|beta|rc)\d+)?', tag)
                or name not in names or type(size) is not int or size < 1
                or not re.fullmatch(r'sha256:[a-f0-9]{64}', digest or '')
                or (url is not None and url != expected)):
            raise ValueError('Invalid UFLinux download metadata')
        if provider == 'r2' and name in assets:
            if assets[name]['digest'] != digest or assets[name]['size'] != size:
                raise ValueError('Conflicting GitHub backup')
            del assets[name]
        assets.setdefault(name, dict(name=name, url=expected, size=size, key=names[name],
                                     updated=None, digest=digest))

    for a in raw['assets']:
        name, url = a['name'], a['browser_download_url']
        if snapshot and url.startswith((DOWNLOAD + '/', R2 + '/')):
            add_download(name, a['size'], a.get('digest'), url, 'r2' if url.startswith(R2 + '/') else 'nginx')
            continue
        if not url.startswith(REPO + '/releases/download/'):
            raise ValueError('Unexpected release asset origin')
        if '-pc-f2fs-' in name or retired.fullmatch(name) or re.search(r'\.part\d+$', name):
            continue
        assets[name] = dict(name=name, url=url, size=a['size'], key=names.get(name),
                            updated=a.get('updated_at'), digest=a.get('digest'))
    blocks = re.findall(r'<!-- uflinux-images-v1 (.+?) -->', raw.get('body') or '')
    if len(blocks) > 1:
        raise ValueError('Ambiguous download metadata')
    if blocks:
        for record in json.loads(blocks[0]):
            if record.get('provider') != 'github':
                add_download(record['name'], record['size'], 'sha256:' + record['sha256'],
                             provider=record.get('provider', 'nginx'))
    return dict(tag=tag, published=raw['published_at'], url=raw['html_url'],
                assets=[assets[name] for name in sorted(assets)])


def load_snapshot(path):
    saved=json.loads(Path(path).read_text())
    return normalize({'tag_name':saved['tag'],'published_at':saved['published'],
        'html_url':saved['url'],'assets':[dict(a, browser_download_url=a['url'],
        updated_at=a.get('updated')) for a in saved['assets']]}, snapshot=True)

def latest(snapshot, *, snapshot_on_error=False):
    """Return the catalog and its build-time source without changing catalog JSON.

    A failed API call fails the build unless the caller asked for the snapshot
    fallback explicitly: publishing whatever the snapshot happened to hold makes
    the same commit publish a different version string on every run.
    """
    try:
        return normalize(fetch(API)), 'github'
    except urllib.error.HTTPError as error:
        if error.code not in (403,429) and error.code < 500 or not snapshot_on_error: raise
        reason=f'GitHub HTTP {error.code}'
    except (urllib.error.URLError, TimeoutError) as error:
        if not snapshot_on_error: raise
        reason=type(error).__name__
    saved=load_snapshot(snapshot)
    print(f'Warning: {reason}; using production release snapshot {saved["tag"]}.',file=sys.stderr)
    return saved, 'snapshot'

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(); p.add_argument('--check',action='store_true'); p.add_argument('--snapshot',type=Path); args=p.parse_args()
    current=normalize(fetch(API))
    if args.snapshot:
        temporary=args.snapshot.with_suffix('.tmp')
        temporary.write_text(json.dumps(current,ensure_ascii=False,indent=2)+'\n')
        temporary.replace(args.snapshot)
        print('Updated release snapshot:',current['tag'])
        sys.exit(0)
    if args.check:
        deployed=fetch(os.getenv('SITE_ORIGIN','https://uflinux.org').rstrip('/')+'/releases.json')
        if current!=deployed:
            hook=os.environ['CLOUDFLARE_PAGES_DEPLOY_HOOK']
            if not hook:
                print('Release snapshot pushed for the Pages Git integration')
                sys.exit(0)
            with urllib.request.urlopen(urllib.request.Request(hook,data=b'',method='POST'),timeout=30) as response:
                print('Triggered Cloudflare rebuild:',response.status)
        else: print('Release catalog unchanged')
    else: print(json.dumps(current,ensure_ascii=False,indent=2))
