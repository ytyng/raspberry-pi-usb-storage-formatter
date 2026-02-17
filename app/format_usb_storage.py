#!/usr/bin/env python3
import datetime
import os
import subprocess
import sys
import time

import RPi.GPIO as GPIO
from user_interfaces import Beeper, LEDBlinker


def main():
    devname = os.environ.get('DEVNAME')
    if not devname:
        print('DEVNAME is not set', file=sys.stderr)
        return 1

    # DEVNAME=/dev/sda when DEVTYPE=disk.
    part_name = devname + '1'

    label = os.environ.get('ID_FS_LABEL')
    if not label:
        label = 'UD' + datetime.date.today().strftime('%Y%m%d')

    # FAT32 label max 11 characters
    if len(label) > 11:
        label = label[:11]

    led_pin = os.environ.get('LED_PIN')
    beep_pin = os.environ.get('BEEP_PIN')
    if led_pin or beep_pin:
        GPIO.setwarnings(False)
        GPIO.setmode(GPIO.BCM)

    dry_run = os.environ.get('DRY_RUN') == '1'

    beeper = Beeper(beep_pin=beep_pin)
    led_blinker = LEDBlinker(led_pin=led_pin)

    beeper.play('info')
    led_blinker.start()

    try:
        if not dry_run:
            # 1. Wipe all filesystem signatures and partition table
            print(f'Wiping {devname}...')
            subprocess.check_call(['sudo', 'wipefs', '-a', devname])

            # 2. Create MBR partition table with a single FAT32 (LBA) partition
            print(f'Creating partition table on {devname}...')
            subprocess.run(
                ['sudo', 'sfdisk', devname],
                input=b'type=c\n',
                check=True,
            )

            # Wait for kernel to recognize the new partition
            time.sleep(1)

            # 3. Format the partition as FAT32
            print(f'Formatting {part_name} (label={label})...')
            subprocess.check_call(
                ['sudo', 'mkfs.fat', '-F', '32', part_name, '-n', label]
            )
            print('Done.')
        else:
            print('Dry run. Not formatting.')
            time.sleep(2)

    except Exception:
        led_blinker.stop()
        beeper.play('failed')
        raise

    led_blinker.stop()
    beeper.play('success')


if __name__ == '__main__':
    exit(main())
