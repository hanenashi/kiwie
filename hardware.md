# Kurobuild hardware

Initial inventory captured 2026-12-14 from native Ubuntu Server 24.04.3 LTS,
running kernel `6.8.0-155-generic` on x86-64.

| Component | Observed |
| --- | --- |
| CPU | Intel Core i7-6700K, 4 physical cores, 8 threads, 4.00 GHz base, 4.20 GHz reported max |
| Motherboard | Gigabyte Z170X-UD3-CF, DMI board version `x.x` |
| RAM | 2 × 8 GiB DDR4, 2400 MT/s configured, two empty DIMM slots, 15.57 GiB reported by Linux |
| GPU | NVIDIA GA106 GeForce RTX 3060 LHR |
| Network | Intel AX210/AX1675-family PCIe Wi-Fi, no wired connection in use |
| SSD | AGI512G17AI178, SATA, firmware S0424A0, 512 GB nominal (476.9 GiB) |
| Partitioning | 1 GiB EFI, 475.9 GiB ext4 root partition, direct partitions |
| Initial root filesystem | 468 GiB total, 437 GiB available before provisioning |
| Swap | Existing 4 GiB installer file plus a 16 GiB dedicated file, about 20 GiB active post-provisioning |
| Initial temperatures | CPU package 26 °C, cores 20–23 °C, Wi-Fi 23 °C, SSD 40 °C |

Kurobuild and Kurochan use the same physical desktop with separate operating
system drives. The Windows and data drives were disconnected for this setup.

## Shared-clock preflight before the next Kurobuild session

Added 2026-12-21. Kurobuild and Kurochan share the motherboard real-time clock
(RTC), even when the other operating system's disks are physically disconnected
or disabled in firmware. Switching disks does not isolate that clock.

Verified evidence:

- Kurobuild ran Ubuntu on this hardware on 2026-12-14 with the Windows/data
  drives disconnected, as recorded above and in `buildlog.md`.
- Windows Kernel-General event 1 and Time-Service event 52 record a forward
  correction of 32,399.739 seconds
  (almost nine hours) at 2026-12-14 23:33:16 Japan local time.
- On 2026-12-21 Windows used Tokyo Standard Time (UTC+09:00), with
  `RealTimeIsUniversal` unset: its RTC convention remained local time.
- Linux's RTC convention was not captured during the earlier build. A UTC/local
  RTC mismatch strongly fits the exact offset, but is not directly verified.
- On 2026-12-21 a Windows NTP probe initially timed out. After the owner allowed
  a time-related firewall prompt, three probes succeeded and measured Windows
  about 3.33 seconds behind `time.windows.com`. This verified probe connectivity,
  not a completed Windows Time service resynchronization. No clock, registry,
  service, or firewall settings were changed by the investigation.

Preparation for the next OS switch, controlled from Beechan with the owner:

1. Before leaving Windows, verify its UTC time, timezone and RTC convention.
   Read-only PowerShell checks: `Get-Date -Format o`,
   `(Get-Date).ToUniversalTime().ToString('o')`, `Get-TimeZone`, and
   `Get-ItemProperty HKLM:\SYSTEM\CurrentControlSet\Control\TimeZoneInformation`.
   Use Windows' normal time synchronization and confirm success before switching;
   keep the timezone at Tokyo. A stopped, manually triggered Windows Time service
   alone is not proof of a fault.
2. After booting Kurobuild, inspect `timedatectl status` and `date -u` through
   Beechan before resuming a build. Check the displayed `RTC in local TZ` value
   and the network synchronization status. Do not infer the RTC convention from
   the displayed timezone or from UTC timestamps in build logs.
3. Make an explicit, coordinated RTC-convention decision. Prefer UTC for both
   systems: Linux should report `RTC in local TZ: no`, and Windows must be
   deliberately configured for UTC RTC interpretation (`RealTimeIsUniversal=1`).
   This is a planned preparation, not an applied change. Coordinate the Windows
   administrator and Linux sudo steps with the owner, then synchronize and verify
   both clocks. Do not blindly toggle one OS's RTC convention or manually shift
   the clock by nine hours to compensate. Record the exact changes and results.
4. On returning to Windows, confirm correct UTC/local time and successful network
   synchronization, and check for another nine-hour correction. If time traffic
   is blocked, diagnose the specific time-service/probe rule with the owner;
   preserve firewall protection. Do not treat probe success as proof that all
   applications or the time service have network permission.

Keep this check in the next-session plan until both OS conventions and the
round-trip behavior have been verified. No OS reinstall or disk repartitioning
is needed for this clock-convention issue. It does not establish the cause of
PIKER's separate Cloudflare challenge failures.

Reference: [systemd RTC controls and UTC recommendation](https://www.freedesktop.org/software/systemd/man/latest/timedatectl.html).

## SSD health

Initial SMART reported overall PASSED and 4,733 power-on hours. The drive also
reported raw counts of 18 reallocated sectors, 18 pending sectors and 73
offline uncorrectable sectors. The ATA error log showed zero errors and the
short offline self-test completed without error. The short test covers a
limited portion of the drive. Keep source and outputs replaceable and check
for changes to the media-error counts during the experiment.

Inventory sources include `lscpu`, DMI board identifiers, filtered
`dmidecode -t memory`, `lspci`, `lsblk`, `df`, `swapon`, hwmon and
filtered `smartctl -a`. Hardware serials and network addresses are omitted.

## SATA fault under workload

On 2026-12-14 at 03:05:31 UTC the kernel reported a fatal SATA interface error
while the dependency sync was writing to the root SSD. Several queued writes
reported ATA bus errors. The driver reset the link and renegotiated 6.0 Gb/s.
After the event SMART still showed 18 reallocated, 18 pending, and 73 offline
uncorrectable sectors. Attribute 199 reported 70 lifetime UDMA CRC errors.
The SATA PHY log reported three commands failed due to interface CRC and seven
COMRESET events. The counts are cumulative. At 03:17 UTC the extended offline test completed
without error, and the measured SMART attributes were unchanged. The extended
test checks the drive internally. The error occurred on the SATA link during
host writes.

Stop sustained builds until the owner can check the existing SATA data cable,
power connection and motherboard port with the machine powered off. Preserve
the Linux SSD and the disconnected Windows/data drives. After the cable check,
boot Kurobuild, confirm the SSD health and SSH services, and resume the same
workspace under the new storage-error guard. A repeated link fault stops the
stage. [Linux libATA error definitions](https://kernel.org/doc/html/v6.11/driver-api/libata.html)

## Replacement cable check

The owner replaced the SATA cable and booted Kurobuild. From 03:27 to 03:29
UTC on 2026-12-14, a direct-I/O scratch file on ext4 completed four 8 GiB
write/flush and read/hash-verification passes with four I/O workers. The test
wrote and verified 32 GiB in 147.6 seconds and removed the scratch file.
SMART UDMA CRC remained at 70, and SMART media counts remained 18 reallocated,
18 pending, and 73 offline uncorrectable. The ext4 error counter was zero. The
kernel journal recorded no new ATA, block I/O, or ext4 errors during the test.
The guarded Chromium workflow resumed using the original workspace. The
retained SMART media counts still matter for longer workloads.
