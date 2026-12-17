"""Exercise an installed native runner using only its retained disc and fresh private test data.

  python -B tests/verify_player.py <installed SLUS-20487 folder> [--output work/verification]

Every run is a new process of the installed runner, muted, with the clock fixed. In order:

1. intro: power-on, the attract film skipped, the title, Game Start, the new game's film and narration skipped, Axl in the
   intro stage. The quick save (the path F5 takes) writes a state at field 12,000, which must hold the intro stage.
2. quick-load: a new process loads that quick save (the path F8 takes) and plays the same presses on: the picture at field
   12,300 must equal the one of the run that never stopped.
3. stage, card-save: the game can only save after a stage. A test patch (written to the private folder, never part of a
   build) sets the stage and area bytes so that the new game starts in stage 4's boss room, and holds Axl's health full;
   Tornado Tonion falls to plain presses, then Save from the menu after the results formats a fresh card and saves to its
   first slot.
4. card-load: a new process boots with that card, picks Continue, loads the first slot and must arrive at the stage select.
"""
import argparse
import hashlib
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile

BOOT_SHA256 = 'd19dd2e618fa62ed81aa6534d9d3d34155c2866cc0f9a4e31849d63f97deab53'
STAGE, AREA, MODE = 0xE430D1, 0xE430D2, 0xE43040     # the game's stage and area bytes, and its mode (7: stage select)
HEALTH = (0x4EE3C0, 0x4EE3C8)                          # Axl's health and its copy (32 is full)
SAVE_DIR = b'BASLUS-20487MEGA_X7'


def fight(start, end):
    """Presses that beat a boss with full health: rapid fire, lock-on, jumps from side to side, a dash now and then."""
    out = [f'{f}:square:3' for f in range(start, end, 5)]
    out += [f'{f}:r2:3' for f in range(start + 2, end, 600)]
    out += [f'{f}:cross+{"left" if (i // 3) % 2 else "right"}:20' for i, f in enumerate(range(start + 40, end, 97))]
    out += [f'{f}:circle:6' for f in range(start + 70, end, 233)]
    return out


def ee_ram(state, boot):
    """The 32 MB of EE memory in a state file: found by the boot program's code, which lies at 0x100000."""
    probe = boot[0x80 + 0x100:0x80 + 0x140]
    data = state.read_bytes()
    at = data.find(probe)
    if at < 0:
        raise RuntimeError(f'No EE memory found in {state}')
    base = at - 0x100 - 0x100000
    return data[base:base + (32 << 20)]


def card_save_data(card):
    """The first 512 bytes of the game's save file on a PS2 memory card image (raw 528-byte pages), or None."""
    data = card.read_bytes()
    if not data.startswith(b'Sony PS2 Memory Card Format'):
        return None
    raw = 528 if len(data) % 528 == 0 else 512
    pages_per_cluster, = struct.unpack_from('<H', data, 0x2A)
    alloc_offset, = struct.unpack_from('<I', data, 0x34)
    for page in range(len(data) // raw):  # a directory entry fills a 512-byte page
        entry = data[page * raw:page * raw + 512]
        mode, = struct.unpack_from('<H', entry, 0)
        if mode & 0x8010 == 0x8010 and not mode & 0x20 and entry[0x40:0x40 + len(SAVE_DIR) + 1] == SAVE_DIR + b'\0':
            cluster, = struct.unpack_from('<I', entry, 0x10)
            first = (alloc_offset + cluster) * pages_per_cluster
            return data[first * raw:first * raw + 512]
    return None


def verify(region, parent):
    region = region.resolve()
    game = region / 'games/mmx7'
    runner = region / 'build/native-mmx7/ps2run.exe'
    if not runner.is_file():
        runner = region / 'build/native-mmx7/ps2run'
    if not runner.is_file() or not (region / 'ready').is_file():
        raise ValueError('Provide the installed SLUS-20487 directory containing the ready marker.')
    boot = (game / 'disc/SLUS_204.87').read_bytes()
    if hashlib.sha256(boot).hexdigest() != BOOT_SHA256:
        raise ValueError('The retained boot executable differs from SLUS-20487 USA.')
    parent.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix='mmx7-play-', dir=parent.resolve()))
    env = dict(os.environ, SDL_AUDIODRIVER='dummy')
    for key in ('PS2_VU_RECORD', 'PS2_VU0_RECORD', 'PS2_TEST_KEYS'):
        env.pop(key, None)
    print('Private verification files:', output, flush=True)

    def run(name, stop, presses=(), *, card=None, capture=(), save=None, load=None, patches=None, keys=None):
        dest = output / name
        dest.mkdir()
        misses = dest / 'misses.txt'
        cmd = [runner, '--disc', game / 'disc.iso', '--game-dir', game, '--no-record', '--rtc', '1700000000',
               '--memcard', card or dest / 'test.ps2', '--frames', stop, '--misses', misses,
               '--frames-dir', dest, '--frame-every', '0']
        for frame in capture:
            cmd.extend(('--frame-at', frame))
        if save:
            cmd.extend(('--save-state', f'{save}:{dest / "checkpoint.state"}'))
        if load:
            cmd.extend(('--load-state', load))
        if patches:
            path = dest / 'test-patch.txt'
            path.write_text(''.join(f'1 {address:x} 1 {value:x}\n' for address, value in patches), encoding='ascii')
            cmd.extend(('--patches', path))
        for event in presses:
            cmd.extend(('--press', event))
        log = dest / 'run.log'
        with log.open('wb') as stream:
            result = subprocess.run(list(map(str, cmd)), cwd=dest, env=dict(env, PS2_TEST_KEYS=keys) if keys else env,
                                    stdout=stream, stderr=subprocess.STDOUT)
        report = log.read_text(encoding='utf-8', errors='replace')
        if result.returncode or f'[ee] stopped after {stop} frames' not in report or (misses.exists() and misses.read_text().strip()):
            raise RuntimeError(f'{name} stopped before its checkpoint or missed a native entry. See {log}')
        for frame in capture:
            pixels = (dest / f'frame_{frame:05}.ppm').read_bytes()
            if not pixels.startswith(b'P6\n') or len(set(pixels.split(b'\n', 3)[-1])) < 4:
                raise RuntimeError(f'Expected a rendered image at frame {frame} in {dest}.')
        if save and not (dest / 'checkpoint.state').is_file():
            raise RuntimeError(f'Missing checkpoint in {dest}')
        print(f'{name} reached frame {stop}', flush=True)
        return dest, report

    # 1, 2: the quick save and the quick load, in two processes
    attract = ['9700:start', '10250:start']                      # skip the attract film; PRESS START BUTTON
    new_game = ['10450:cross', '10950:start', '11250:start']     # Game Start; skip the film and the narration
    walk = ['12010:right:200', '12100:square:3', '12150:cross:20', '12220:right+square:60']
    quick_card = output / 'quick' / 'test.ps2'
    quick_card.parent.mkdir()
    intro, said = run('intro', 12400, attract + new_game + walk, card=quick_card, capture=[12300], save=10400,
                      keys='12000:save')
    quick = sorted((quick_card.parent / 'states').glob('quick_*.state'))
    if 'Saved (F5)' not in said or len(quick) != 1:
        raise RuntimeError(f'The quick save did not report itself. See {intro / "run.log"}')
    ram = ee_ram(quick[0], boot)
    if ram[STAGE] != 0 or ram[HEALTH[0]] != 32:
        raise RuntimeError('The quick save was not made in the intro stage with Axl at full health.')
    resumed, said = run('quick-load', 12400, walk, card=quick_card, capture=[12300], keys='100:load')
    if 'Loaded (F8)' not in said:
        raise RuntimeError(f'The quick load did not report itself. See {resumed / "run.log"}')
    frame = 'frame_12300.ppm'
    if (intro / frame).read_bytes() != (resumed / frame).read_bytes():
        raise RuntimeError('The picture after the quick load differs from the uninterrupted run.')

    # 3: a stage's end, then Save onto a fresh card
    full = [(HEALTH[0], 0x20), (HEALTH[1], 0x20)]
    talk = [f'{f}:cross:4' for f in range(12000, 13001, 200)]   # the boss's introduction
    results, _ = run('stage', 18010, new_game + talk + fight(13200, 17150), load=intro / 'checkpoint.state', save=18000,
                     patches=[(STAGE, 4), (AREA, 2)] + full)
    card = output / 'test-memory-card.ps2'
    menu = [f'{f}:cross:4' for f in range(18010, 18901, 90)]      # the results and the navigator's words on rank
    menu += ['18990:down:4', '19040:cross:4',                     # "play the same stage again?": No
             '19380:down:4', '19430:down:4', '19480:cross:4',     # Retry / Stage Select / Save: Save
             '19680:up:4', '19730:cross:4',                       # save the current game data? Yes
             '21180:up:4', '21230:cross:4',                       # the card is unformatted: format it? Yes
             '21620:cross:4', '22080:cross:4',                    # the save file is made; the first slot
             '22380:up:4', '22430:cross:4']                       # save to this slot? Yes
    saved, wrote = run('card-save', 23300, menu, card=card, load=results / 'checkpoint.state', patches=full,
                       capture=[23250])
    data = card_save_data(card) if card.is_file() else None
    if not card.is_file() or card.stat().st_size != 8650752 or not re.search(r', [1-9]\d* page writes', wrote):
        raise RuntimeError(f'The in-game Save did not write a formatted memory card. See {saved / "run.log"}')
    if not data or not any(data):
        raise RuntimeError(f'The memory card holds no saved game. See {saved / "run.log"}')

    # 4: a new process loads it from the title
    loaded, _ = run('card-load', 11400, ['6000:start', '6370:cross', '7520:cross', '8620:cross', '8800:up:4', '8850:cross:4'],
                    card=card, capture=[11300], save=11350)  # the run goes on past the checkpoint (11400)
    ram = ee_ram(loaded / 'checkpoint.state', boot)
    if (ram[STAGE], ram[AREA], ram[MODE]) != (0xFF, 0xFF, 7):
        raise RuntimeError(f'The loaded game did not reach the stage select. See {loaded / "run.log"}')
    print('The picture matched after a quick load in a new process. The game saved to a fresh card after a stage, and a new process '
          'loaded it to the stage select.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('region', type=Path, help='installed SLUS-20487 folder')
    parser.add_argument('--output', type=Path, default=Path('work/verification'))
    options = parser.parse_args()
    verify(options.region, options.output)
