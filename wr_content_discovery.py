"""Find mod containers without widening write access to native game packages."""
import os
from pathlib import Path
import re
import stat


def linked(path):
    return path.is_symlink() or (os.name == 'nt' and path.exists() and bool(path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT))


def protected_folder(name):
    name = name.casefold()
    return name == 'work' or name.startswith('.') or any(word in name for word in ('backup', 'respaldo', 'disabled'))


def native(stem):
    return stem.casefold() == 'global' or bool(re.fullmatch(r'pakchunk\d+(?:optional)?-Windows', stem, re.I))


class PackageScope:
    def __init__(self, manager):
        from wr_content_sando import catalogue
        stock = manager.tools.stock.resolve()
        self.root = stock if manager.mods.is_relative_to(stock) else (manager.mods.parent if manager.mods.name == '~mods' else manager.mods)
        self.stems = {item['stem'] for item in catalogue().values()}
        self.stems.update(Path(name).stem for item in catalogue().values() for name in item['companion'])

    def allows(self, value):
        path = Path(value)
        if path.suffix not in ('.pak', '.utoc', '.ucas', '.json') or native(path.stem): return False
        stem = path.name.removesuffix('.stage.json') if path.name.endswith('.stage.json') else path.stem
        if stem not in self.stems and not re.fullmatch(r'pakchunk99-Wrcg[A-Za-z0-9_]+_P', stem): return False
        if path.suffix == '.json' and not path.name.endswith('.stage.json'): return False
        try: relative = path.absolute().relative_to(self.root)
        except ValueError: return False
        if '..' in relative.parts or any(protected_folder(p) for p in relative.parts[:-1]): return False
        current = path
        while current != self.root:
            if linked(current): return False
            current = current.parent
        return not linked(self.root) and path.resolve().is_relative_to(self.root.resolve())


def containers(manager, *, extension='.utoc'):
    root = manager.package_scope.root if hasattr(manager, 'package_scope') else manager.mods
    stock = Path(getattr(getattr(manager, 'tools', None), 'stock', root)).resolve()
    for current, dirs, names in os.walk(root, followlinks=False):
        parent = Path(current)
        dirs[:] = [name for name in dirs if not protected_folder(name) and not linked(parent/name)]
        for name in sorted(names):
            path = parent/name
            if path.suffix.lower() != extension or linked(path): continue
            if native(path.stem) and parent.resolve() == stock: continue
            yield path


def folders(manager):
    if not hasattr(manager, 'package_scope'): return [manager.mods, manager.disabled]
    discovered = sorted({path.parent for ext in ('.utoc', '.pak') for path in containers(manager, extension=ext)})
    return list(dict.fromkeys([manager.mods, manager.disabled, *discovered]))


def menu_paths(manager):
    from wr_content import is_menu
    return [path for path in containers(manager) if is_menu(path.stem)]


def relocation(manager, records):
    from wr_content import record_files
    changes = {}
    for row in records:
        if not row['active']: continue
        folder = row.get('folder', row['path'].parent)
        # Manual imports are copied by synchronize; normalize only installed packages.
        if not folder.is_relative_to(manager.package_scope.root): continue
        sources = ([folder] if folder != manager.mods else []) + row.get('duplicate_folders', [])
        for source_folder in sources:
            for name in record_files(row):
                source, target = source_folder/name, manager.mods/name
                if source_folder != folder and name not in row['data']['files'] and not source.exists(): continue
                if source == target: continue
                if target.exists():
                    if manager.hashes.file(target) != manager.hashes.file(source):
                        raise ValueError('Dos versiones distintas del mismo paquete: '+str(target)+' / '+str(source))
                elif target in changes and manager.hashes.file(changes[target]) != manager.hashes.file(source):
                    raise ValueError('Dos versiones distintas del mismo paquete: '+name)
                else: changes[target] = source
                changes[source] = None
    return changes
