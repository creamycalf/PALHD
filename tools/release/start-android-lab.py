"""Start a new headless AVD with all writable state inside this experiment."""
from pathlib import Path
import json, os, subprocess, shutil, argparse, time
parser = argparse.ArgumentParser()
parser.add_argument('--gpu', default='host', choices=['off','host','swiftshader','swiftshader_indirect','software','angle'])
options = parser.parse_args()
root = Path(__file__).resolve().parents[2]
sdk = Path(r'F:\aiworkspace\codexworkspace\musicdl\.android-toolchain\sdk')
lab = root / 'android-lab'
avds = lab / 'avd'
avd = avds / 'pal98_hd_lab.avd'
avd.mkdir(parents=True, exist_ok=True)
image = sdk / 'system-images/android-35/default/x86_64'
(avds / 'pal98_hd_lab.ini').write_text(f'avd.ini.encoding=UTF-8\npath={avd}\ntarget=android-35\n')
(avd / 'config.ini').write_text('\n'.join([
    'AvdId=pal98_hd_lab', 'avd.ini.displayname=PAL98 HD Isolated Lab', 'abi.type=x86_64',
    'hw.cpu.arch=x86_64', 'hw.cpu.ncore=2', 'hw.ramSize=2048', 'hw.gpu.enabled=yes',
    'hw.gpu.mode=swiftshader_indirect', 'hw.lcd.width=1280', 'hw.lcd.height=800',
    'hw.lcd.density=160', 'hw.keyboard=yes', 'hw.initialOrientation=landscape',
    'disk.dataPartition.size=6G', 'image.sysdir.1=' + str(image), 'tag.id=default',
    'showDeviceFrame=no', 'fastboot.forceColdBoot=yes', 'PlayStore.enabled=false']) + '\n')
env = os.environ.copy()
portable = root / 'portable-tools/android-emulator'
if not (portable / '.workspace-copy').exists():
    shutil.copytree(sdk / 'emulator', portable, dirs_exist_ok=True)
    # This host's child loader does not find the emulator's lib64 DLLs via
    # PATH. App-local copies resolve them without a system installation.
    for library in (portable / 'lib64').glob('*.dll'):
        shutil.copy2(library, portable / 'qemu/windows-x86_64' / library.name)
    (portable / '.workspace-copy').write_text(str(sdk / 'emulator'))
env.update(ANDROID_AVD_HOME=str(avds), ANDROID_USER_HOME=str(lab), ANDROID_EMULATOR_HOME=str(lab),
           ANDROID_HOME=str(sdk), ANDROID_SDK_ROOT=str(sdk), TEMP=str(root / 'portable-tools/temp'), TMP=str(root / 'portable-tools/temp'))
env['PATH'] = os.pathsep.join(str(portable / part) for part in ['lib64', 'lib64/gles_swiftshader', 'lib64/vulkan']) + os.pathsep + env['PATH']
env['ANDROID_EMULATOR_LAUNCHER_DIR'] = str(portable)
env['ANDROID_EMU_ENABLE_CRASH_REPORTING'] = '0'
env['ANDROID_EMU_DISABLE_CRASHHANDLER'] = '1'
command = [str(portable / 'qemu/windows-x86_64/qemu-system-x86_64-headless.exe'), '-avd', 'pal98_hd_lab', '-port', '5582', '-no-window', '-no-audio', '-no-snapshot', '-gpu', options.gpu, '-feature', '-Vulkan', '-no-boot-anim', '-verbose', '-crash-report-mode', 'disabled', '-no-metrics']
with (lab / 'emulator.log').open('w') as log:
    process = subprocess.Popen(command, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
(lab / 'process.json').write_text(json.dumps({'pid': process.pid, 'command': command, 'workspace_state': str(lab)}, indent=2))
print('Started isolated headless emulator PID', process.pid, flush=True)
code = process.wait()
report = {'exit_code': code, 'hex': hex(code & 0xffffffff), 'gpu': options.gpu, 'time': time.strftime('%Y-%m-%d %H:%M:%S')}
(lab / 'last-exit.json').write_text(json.dumps(report, indent=2))
shutil.copy2(lab / 'emulator.log', lab / ('emulator-' + options.gpu + '-last.log'))
print('EMULATOR EXIT:', json.dumps(report), flush=True)
raise SystemExit(code)

