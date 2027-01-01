# ZWRT for Skyworth SK-D840L（中国移动 4×GE / HW V2.0）

> [!CAUTION]
> **刷机前务必确认版本：本固件仅适用于 Skyworth SK-D840L「中国移动版」——HW V2.0 / vid=4（TDY0A）/ 4×GE（全千兆，无 2.5G 网口）/ 无 Wi-Fi。**
>
> 上游 [fxfall/ZWRT](https://github.com/fxfall/ZWRT) 自带一个**完全同名**的 `skyworth_sk-d840l` 板型，但那是**中国电信版**（HW 133s / vid=5 / 1×2.5G+3×GE / 22 MiB raw FIT + 224 MiB UBI），分区布局与启动槽均不同。**两者严禁互刷，刷错将直接变砖。**
>
> 刷机前请核对原机参数：`BoardType=SK-D840L`、`BoardVID=4`、`GEPort=4`、`2.5GE=0`、`WifiDevNum=0`（硬件 V2.0 / 软件 V2.0.0），全部吻合才可刷写。

> [!NOTE]
> 已实机验证并固化的版本：**fxfall/ZWRT `7ed52d7`**（ZFP V4.0，Linux 7.3.9）——已完成编译、SHA256 校验、FIT/DTB 校验、TFTP 内存验证与 sysupgrade 固化，冷启动复验通过，硬件加速自检 9/9 PASS。自动编译现已改为每 3 天跟随上游 `master` 最新提交，新产物以 `upstream-build-info.txt` 中的 SHA 为准，刷机前请做实机核对。

面向**创维 Skyworth SK-D840L**（ZX279133，纯有线 4×GE 光猫，中国移动 HW V2.0 / vid=4）的 ZWRT 固件适配工程。本仓库只保存板级适配文件与构建/同步脚本；固件主体由 GitHub Actions 跟随上游主分支（`master`）编译产出。

## 固件来源

- **上游源码**：[fxfall/ZWRT](https://github.com/fxfall/ZWRT) 主分支（`master`；原 `next` 分支已合并退役），ZFP V4.0 全栈硬件加速，基于 ImmortalWrt 25.12 / Linux 7.3.9。
- **人工验证基线**：commit `7ed52d73613356e5d33b78e6d1561c721df80dd1`（2026-12-17），见 `configs/upstream-fingerprint.json`。自动编译不再钉死该 SHA，而是跟随 `master` HEAD，实际版本记录在产物 `upstream-build-info.txt`。
- **构建产物**：[GitHub Actions 编译记录](https://github.com/JK-Lau/d840l-fxfall-build/actions/workflows/build-d840l.yml)，每 3 天 10:28（北京时间）自动编译，产物上传为 `ZWRT-SK-D840L-fxfall` artifact，也可手动触发。
- **本仓库职责**：提供中国移动版 `skyworth_sk-d840l` 板级 DTS、镜像 profile 与 defconfig，编译时注入上游源码树，覆盖上游同名的中国电信版 D840L 板级文件（1×2.5G+3×GE / vid=5，硬件不同，切勿混用）。上游对 `community/*.mk` 与 `zte/*.dts` 采用通配自动加载，无需修改任何公共文件。

## 固件特色

- **纯有线、无无线组件**：镜像中不含任何 Wi-Fi 驱动/固件、hostapd/wpad、mesh、漫游（usteer）等包。板型 profile 在源码层就不选这些包，不依赖后期裁剪。
- **完整的 ZFP V4.0 硬件加速**：NPU 硬件转发、fnoffload 流卸载、nftables flowtable offload、PPPoE/隧道/ACL 加速、OMCI/PON SerDes 加速、SQM 硬件队列（`npu-qos`）。实机 `zwrt-ppu-selftest --all` 自检 9/9 全通过。
- **原厂布局兼容**：使用 stock zxboot 的 `kernel1` 纯 FIT 槽（`#conf@133`），不改 U-Boot 环境变量；rootfs 使用 196 MiB 拼接动态 UBI（concat UBI），保留原厂校准分区只读。
- **LAN/WAN MAC 原生正确**：`zte-ponctl apply-mac` 正确分配 lan1–lan4 为 base+1…base+4，无需额外补丁。
- **自动跟随上游**：每 3 天自动跟随 `master` 编译，并配套指纹漂移提醒与人工验证基线机制（详见「自动编译与长期同步」）。

## 硬件信息

| 项目 | 值 |
|---|---|
| 机型 | **Skyworth SK-D840L 中国移动版**（HW V2.0，vid=4 / TDY0A，10G PON ONU，纯有线 4×GE，无 Wi-Fi） |
| 版本区分 | **仅中国移动 4×GE 版**；不兼容上游同名的中国电信版（vid=5 / HW 133s，1×2.5G+3×GE，不同分区布局） |
| SoC | ZTE ZXIC ZX279133，双核 Cortex-A53 |
| 内存 | 512 MiB DDR，实际可用约 410 MiB |
| 闪存 | 256 MiB SPI-NAND（Winbond W25N02KV），128 KiB 擦除块 |
| 网口 | 4×GE：MDIO0 上的内部 PHY 0xa–0xd → port@0–3 → lan1–lan4；无 2.5G RJ45 |
| 无线 | 无板载 Wi-Fi / PCIe |
| 光口 | XG-PON/GPON 自适应，GN28L9x BOSA，I2C 位于 gpio0.7/0.8 |
| BoardInfo | SK-D840L，vid=4（TDY0A），GEPort=4，2.5GE=0，WifiDevNum=0 |
| U-Boot | stock zxboot（U-Boot 2021.01-svn289318），FIT 配置 `#conf@133`，kernel1 槽 @0x2200000 |
| 分区表 | boot 2M / kernel0 32M / kernel1 32M / others 6M / parameter tags 4M / usercfg 8M / middleware 4M / wlan 4M / 后段 164M；concat UBI 196M |

## 注意事项

- **仅限 SK-D840L 中国移动 4×GE 版（HW V2.0 / vid=4）**：上游同名的中国电信版（vid=5 / 1×2.5G+3×GE）及其他机型的分区表、U-Boot 与板级 DTS 均不同，严禁跨版本、跨机型刷写。
- **刷机前全量备份**：务必先完成 14 个 MTD 分区的完整备份并校验 SHA256，尤其 `wlan` 与 `usercfg` 分区——BOSA 光校准数据只存在这里，丢失会导致光口无法正常工作。
- **刷写过程勿断电**：sysupgrade 写 flash 期间断电可能导致设备无法启动。
- **无光纤时自检状态**：未接光纤或未完成运营商认证时，PON 自检会显示 `onu_state=O1`、`service_ready=0`，属正常现象，不代表硬件加速异常。
- **升级前先验证**：每次自动编译产出新版本后，建议先用 initramfs（TFTP 内存启动）验证，再 sysupgrade 固化。
- **首次刷写或救砖**：可通过串口在 U-Boot 下用 TFTP 载入 initramfs 验证：

  ```text
  setenv ipaddr 192.168.1.1
  setenv serverip 192.168.1.40
  tftpboot 0x88000000 <initramfs>.itb
  bootm 0x88000000#conf@133
  ```

  内存启动不写 flash，失败直接断电即可回到原系统。

## 自动编译与长期同步

- **自动编译**：`build-d840l.yml` 每 3 天 10:28（北京时间，`28 2 */3 * *`）自动跟随 fxfall/ZWRT `master` 最新提交编译；编译时会注入本仓库的 SK-D840L（中国移动 4×GE / HW V2.0）DTS、profile 与 defconfig，覆盖上游同名的中国电信版本板级文件，并把实际使用的上游 SHA 写入产物 `upstream-build-info.txt`。
- **变更提醒**：`check-upstream.yml` 每 3 天 10:26 检查上游主线与人工验证基线的差异；若硬件相关共享文件（基础 `.dtsi`、`image/Makefile`、`pon-onus.mk`）变化，会开 issue 提醒，构建日志也会给出非阻断警告。
- **刷新人工验证基线**：实机核对无误后，可运行 `sync-upstream.yml` 并填入目标 SHA 更新 `configs/upstream-fingerprint.json`（若确认上游变化不影响本板型，可勾选 `force_sync`）。
- 每次自动编译产物安装前，按上面「注意事项」先用 initramfs 实机核对，再决定是否固化。

## 许可

本项目中的板级适配代码、脚本与文档采用 **GPL-2.0** 许可证，详见 [LICENSE](LICENSE)。固件主体（上游 ZWRT / ImmortalWrt / Linux 内核及各软件包）遵循各自上游的开源许可证。
