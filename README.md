# ZWRT for Skyworth SK-D840L (fxfall mainline)

> [!NOTE]
> 初始 pin：fxfall/ZWRT `7ed52d7`（ZFP V4.0，Linux 7.3.9，2026-12-17）。正在首次编译；产物尚未下载与实机验证。安装前请按「验证与安装」用 initramfs TFTP 启动核对。

## 为什么用这个底座

Heroicus/ZWRT-G100S 是围绕 G100S（有 Wi-Fi、下行光口、硬件加速界面）定制的 fork。SK-D840L 是**纯有线 4×GE、无 Wi-Fi、无下行光**的机型，在 Heroicus 上只能靠 `files/` 覆盖层隐藏界面、用 defconfig 逐项关包——每次同步上游都要重打这些补丁。

fxfall/ZWRT 上游主线（ZFP V4.0）原生就支持同系列的 `skyworth_sk-d840n` 纯有线机型，**在源码层按板型区分包**：`skyworth_sk-d840n` 板型不拉入任何 Wi-Fi / miniolt（下行光 PON）/ usteer / mesh 包。本工程只是往上游加一个 `skyworth_sk-d840l` 板型，从源头就是干净的，可长期跟随上游同步。

按用户决定：**保留 ZX279133 的 NPU 硬件加速包**（`kmod-zte-npu` / `npu-qos` 等）——这是 SoC 真实存在的能力，不是 G100S 的 Wi-Fi 残留。

## 硬件事实（实机采集）

| 项目 | 值 |
|---|---|
| SoC | ZTE ZX279133，双核 Cortex-A53，~410 MiB 可用内存 |
| 闪存 | 256 MiB SPI-NAND（Winbond W25N02KV），128 KiB 擦除块 |
| 网口 | 4×GE：MDIO0 上的内部 PHY 0xa..0xd → port@0..3 → lan1..lan4（无 2.5G RJ45） |
| 无线 | 无板载 Wi-Fi / PCIe |
| 光口 | XG-PON/GPON 自适应，GN28L9x BOSA，gpio0.7/0.8 I2C |
| BoardInfo | SK-D840L，vid=4（TDY0A），GEPort=4，2.5GE=0，WifiDevNum=0 |
| U-Boot | stock zxboot（U-Boot 2021.01-svn289318），FIT `#conf@133`，kernel1 槽 @0x2200000 |
| 分区 | 与 SK-D840N 逐字节一致：boot 2M / kernel0 32M / kernel1 32M / others 6M / parameter tags 4M / usercfg 8M / middleware 4M / wlan 4M / 后段 164M；concat UBI 196M |

## 工程结构

```
target/linux/zte/files/arch/arm64/boot/dts/zte/zx279133-skyworth-sk-d840l.dts  # 实机验证过的板级 DTS
target/linux/zte/image/boards/community/skyworth_sk-d840l.mk                    # 板型 profile（继承 zxboot-ubi）
configs/skyworth-sk-d840l.defconfig                                             # 最小 config（3 行 + initramfs）
configs/upstream-fingerprint.json                                               # 硬件兼容指纹闸门基线
scripts/check_upstream.py                                                       # 只读检测上游新提交
scripts/sync_upstream.py                                                        # 指纹闸门 + 推进 pin + 触发编译
.github/workflows/build-d840l.yml                                               # 云编译（pin 固定 SHA）
.github/workflows/check-upstream.yml                                            # 每天检查上游，必要时开 issue
.github/workflows/sync-upstream.yml                                             # 手动同步（可选 force）
```

DTS/profile 由 build workflow 在编译时注入固定 SHA 的上游源码树。fxfall v4.0 对 `community/*.mk` 和 `zte/*.dts` 通配自动加载，无需改任何公共文件。

## 验证与安装

1. `Actions → Build ZWRT for Skyworth SK-D840L → Run workflow`，等待编译完成。
2. 下载 `ZWRT-SK-D840L-fxfall` artifact，核对 `SHA256SUMS.txt`（`sha256sum -c SHA256SUMS.txt`）。
3. **TFTP 内存验证**（不写 flash，失败断电即回原系统）：

   ```text
   setenv ipaddr 192.168.1.1
   setenv serverip 192.168.1.40
   tftpboot 0x88000000 <initramfs>.itb
   bootm 0x88000000#conf@133
   ```

4. 起来后核对：`ip -br link`（lan1–lan4 依次为 base+1..+4）、`cat /proc/mtd`（14 分区）、`dmesg | grep -i ubi`（concat UBI）、`zte-ponctl ddm`（光口读数非假值）。
5. 全部通过后再 `sysupgrade` 固化；刷写前确认已完成全分区备份（尤其 `wlan`/`usercfg` 的 BOSA 校准）。

## 长期同步

- `check-upstream.yml` 每天检查 fxfall 主线新提交。若硬件相关共享文件（基础 `.dtsi`、`image/Makefile`、`pon-onus.mk`）未变，开 issue 提示可同步；若变了，开 issue 要求人工复核。
- 人工确认后运行 `sync-upstream.yml`，填入 SHA。脚本推进 pin、更新指纹基线、提交并触发重新编译。
- 若确认指纹变化不影响 D840L，勾选 `force_sync` 跳过闸门。
- 每次同步后仍需按上面「验证与安装」做 initramfs 实机核对，不要跳过。
