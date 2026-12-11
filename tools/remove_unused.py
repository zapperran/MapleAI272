"""One-time cleanup: deletes files MapleAI no longer uses, and turns the 'resources' folder into plain files so
Git can upload the class books.

    python tools/remove_unused.py          (close MapleAI first; run from the MapleAI folder)

Afterwards press  Update > MapleAI on GitHub > Push  and the deletions go to GitHub too.
"""

import os
import shutil
import stat
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

UNUSED = [
    # the old hosted/TensorFlow rune reader, replaced by src/detection/local_solver.py
    'assets/rune_model_rnn_filtered_cannied',
    'assets/label_map.pbtxt',
    # the cash shop feature was removed
    'assets/cash_shop_entry.png',
    'assets/cash_shop_exit.png',
    # duplicate minimap corner pictures from an early attempt
    'assets/minimap_tl_template (1).png',
    'assets/minimap_br_template (1).png',
    # old panels nothing opens any more (the Routine/Details boxes on View, Status on Edit)
    'src/gui/view/routine.py',
    'src/gui/view/details.py',
    'src/gui/edit/status.py',
    # debug copy of the capture code, and a stray saved key file
    'src/modules/capture_debug.py',
    'src/command_book/resources',
    # test files from setting up the local rune solver
    'rune.png',
    'rune_check.py',
    # pointed at the old community 'resources' repo, which MapleAI no longer downloads
    '.gitmodules',
]


def _writable(func, path, _):
    os.chmod(path, stat.S_IWRITE)
    func(path)


def remove(rel):
    path = os.path.join(ROOT, *rel.split('/'))
    if os.path.isdir(path):
        shutil.rmtree(path, onerror=_writable)
    elif os.path.isfile(path):
        os.chmod(path, stat.S_IWRITE)
        os.remove(path)
    else:
        return False
    parent = os.path.dirname(path)
    while parent != ROOT and os.path.isdir(parent) and not os.listdir(parent):     # empty folders go too
        os.rmdir(parent)
        parent = os.path.dirname(parent)
    return True


def main():
    removed = [rel for rel in UNUSED if remove(rel)]
    for rel in removed:
        print('removed', rel)
    print('%d item%s removed, %d already gone.' % (len(removed), '' if len(removed) == 1 else 's', len(UNUSED) - len(removed)))

    nested = os.path.join(ROOT, 'resources', '.git')
    if os.path.isdir(nested):
        shutil.rmtree(nested, onerror=_writable)
        print("removed resources/.git: 'resources' is now plain files, so the class books can be uploaded.")
    for name in ('.gitignore', '.gitattributes'):                   # leftovers of the old community repo
        path = os.path.join(ROOT, 'resources', name)
        if os.path.isfile(path):
            os.remove(path)
            print('removed resources/' + name)
    print('Done. Now press Update > MapleAI on GitHub > Push.')


if __name__ == '__main__':
    try:
        main()
    except OSError as e:
        sys.exit('Could not finish (%s). Close MapleAI and try again.' % e)
