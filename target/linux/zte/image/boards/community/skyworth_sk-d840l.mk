# SPDX-License-Identifier: GPL-2.0-only
#
# Skyworth SK-D840L (China Mobile non-Wi-Fi 4xGE 10G PON ONU, HW V2.0,
# vid=4/TDY0A): ZX279133 dual A53, ~410 MiB usable DDR, 256 MiB SPI-NAND
# (Winbond W25N02KV), FOUR internal GE PHYs on MDIO0 (0xa..0xd, no 2.5G
# RJ45, no Wi-Fi, no downstream PON).
#
# Stock `zxboot` (U-Boot 2021.01-svn289318) boots pure-FIT `kernel1`
# (32 MiB @ 0x02200000) using `#conf@133` with zero U-Boot env changes,
# paired with a 196 MiB concatenated dynamic UBI (ubiconcat0 + ubiconcat1).
# Partition layout is byte-for-byte identical to the upstream SK-D840N.
#
# Kept from the SK-D840N sibling: stock zxboot FIT slot + concat UBI, and
# the ZX279133 NPU hardware offload packages (the SoC really has an NPU;
# this is not a G100S Wi-Fi left-over). No Wi-Fi / miniolt / usteer /
# mesh packages are pulled in by this profile.

define Device/skyworth_sk-d840l
  $(Device/zte-xgpon-onu-zxboot-ubi)
  DEVICE_VENDOR := Skyworth
  DEVICE_MODEL := SK-D840L
  DEVICE_DTS := zx279133-skyworth-sk-d840l
  DEVICE_DTS_CONFIG := conf@133
  SUPPORTED_DEVICES := skyworth,sk-d840l
endef
TARGET_DEVICES += skyworth_sk-d840l
