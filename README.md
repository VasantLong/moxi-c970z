# moxi-c970z

MOXI C970Z（Android 4.0.4 / API 15，Freescale i.MX 6SoloLite，825×1200 墨水屏）的书香中国阅读器（`com.cy.chineseonline`）手写补丁、临时 root 与设备调试脚本。

> 仅用于自己拥有的设备。仓库不包含原厂 APK、打补丁 APK、JRE 或反编译 smali 树；工具和 APK 都在本地按脚本获取/构建（`tools/`、`work/` 已忽略）。

## 设备事实

| 项目 | 值 |
| --- | --- |
| 系统 | Android 4.0.4，构建 `C970Z.2017-10-11` |
| SoC | Freescale i.MX 6SoloLite（ARMv7，Cortex-A9 系） |
| 屏幕 | 825×1200 墨水屏，竖屏，app 825×1152，`ro.sf.hwrotation=270` |
| 触摸 | `fts_ts`，`/dev/input/event1`，映射：screen `(x,y)` → raw `(rx=y, ry=825-x)` |
| 电磁笔 | `hanvon_tp`，`/dev/input/event2`，ABS_X 0–1200、ABS_Y 0–825、PRESSURE 0–1023 |
| 笔尾橡皮 | `BTN_TOOL_RUBBER(321)` + PRESSURE 1023；Android `getToolType(0)==4` |
| 设备 shell | 极简：无 `grep`/`head`/`tail`/`cp`/`strings`/`uiautomator`，过滤放主机侧 |
| ADB | 默认无线 `192.168.3.83:5555`（用 `MOXI_SERIAL` 覆盖）；TCP 模式下 USB ADB 易 `offline` |

长时间 `adb pull`/`install` 可能超过 60 秒；脚本对 adb 操作默认设 `MOXI_ADB_TIMEOUT=180` 秒。

## 组件

- `patches/smali.patch`：6 个 smali 文件的最小 unified diff（基于 C970Z 原厂 launcher 反编译树）
  - `EpdControllerManager`：native 直写坐标变换 `(Lx,Ly)→(Ly,825-Lx)`；`enablePost` 按 View 记录刷新状态
  - `BrushView`：ACTION_DOWN 直接落笔、删除 MOVE 日志、橡皮 CLEAR/alpha255/`enablePost(1)`、笔尾自动切换橡皮并在抬起后恢复
  - `SmartReader`/`ReadingNoteActivity`/`BookShelfActivity`：点击防抖 1000ms→100ms、手写/橡皮按钮文字立即刷新；`ReadingNoteActivity` 右上角加返回按钮 `ll_back`（复用保存确认）；`ReaderView` 笔尾直接交给 `BrushView`
- `scripts/fetch-tools.sh`：下载 smali/baksmali 2.5.2 及依赖到 `tools/libs/`、静态 ARM32 busybox 到 `tools/busybox-armv7l`（`BUSYBOX_URL` 可覆盖，下载后校验 ELF32 ARM）；无系统 Java 时下载 Adoptium Temurin 8 JRE 到 `tools/jre/`（首次约 2 分钟，已有文件会跳过；调用时给足超时 ≥180s）
- `scripts/moxi-adb.sh`：统一 adb 包装器（默认带 `-s` 与超时）；`install-busybox` 推送并验证 `/data/local/tmp/busybox`，`bsh '<cmd>'` 走 busybox sh，`getprop [regex]` 在主机侧过滤，其他参数透传 adb
- `scripts/build-patched-apk.sh`：baksmali → 应用 `patches/smali.patch` → 修 `bottom_menu.xml` → smali assemble → Master Key 重打包 `work/ca_launcher-patched.apk`
- `scripts/patch_bottom_menu.py`：把 `res/layout/bottom_menu.xml` 中 8 个 `visibility=2`(GONE) 改为 0(VISIBLE)，保持 XML 等长
- `scripts/build_patched_apk.py`：把打过补丁的 `classes.dex` / `bottom_menu.xml` 作为 ZIP **首个**同名条目，保留原签名条目在最后（Android 运行时读首个、JarVerifier 校验最后 → 保留原平台签名与 `android.uid.system`）；STORED 条目保持 4 字节对齐
- `scripts/build-exploit.sh`、`scripts/root-exec.sh`：交叉编译 ARM32 静态 `ptracepatch`/`payload`，推送并执行 root 命令
- `scripts/install-patched-apk.sh`：带超时的 `adb install -r`
- `scripts/wait-foreground.sh`：轮询等待指定包到前台（主机侧过滤）
- `scripts/moxi-adb.sh`：设备端命令入口（见下节）
- `scripts/adb_tap.py`、`scripts/adb_screenshot.py`：event1 坐标点击与可靠截图（`screencap` 写设备再 `pull`，`exec-out screencap` 在此设备会失败）
- `device/`：设备侧脚本（探测、精简、清理、启动内置笔记、笔/橡皮注入）
- `exploit/`：`ptracepatch.c`、`payload.c`/`payload.S` 及未采用实验源码，详见 `exploit/README.md`
- `tests/`：标准库 `unittest` 契约测试（AXML 补丁、Master Key APK 构建、moxi-adb/busybox 与设备脚本 applet 约束）

## 构建补丁 APK

依赖：Python 3、`curl`、`tar`、`patch`、`adb`、`unzip`。

1. 从自己的设备拉取原厂 APK（大文件，给足超时）并校验 ZIP 完整：

```bash
mkdir -p work
timeout 300 adb -s 192.168.3.83:5555 pull /system/app/ca_launcher.apk work/ca_launcher.apk
unzip -t work/ca_launcher.apk >/dev/null
unzip -l work/ca_launcher.apk | grep -E 'classes.dex|res/layout/bottom_menu.xml'
```

2. 获取工具并构建、安装：

```bash
bash scripts/fetch-tools.sh
bash scripts/build-patched-apk.sh        # work/ca_launcher.apk -> work/ca_launcher-patched.apk
bash scripts/install-patched-apk.sh      # 约 50–70s，超时 180s
```

- 不要对产物再跑 `zipalign` / `apksigner` / 重签名：Master Key 依赖「首个条目被运行时读取、最后一个原条目被签名校验」的结构和原 `META-INF`。
- 原 APK 与该补丁按 `C970Z.2017-10-11` 构建匹配；其他构建 patch 可能冲突或偏移不符，需重新核对。
- 可用环境变量：`MOXI_SERIAL`、`MOXI_ADB`、`MOXI_ADB_TIMEOUT`、`MOXI_WORK`、`MOXI_TOOLS`、`MOXI_JAVA`、`MOXI_ZIG`、`MOXI_EXPLOIT_OUT`、`MAVEN_REPO`、`BUSYBOX_URL`、`MOXI_BUSYBOX`。

## 临时 root

`/system/bin/run-as` 为 setuid root。`ptracepatch` 只改其页缓存两个 4 字节字（offset `0x2f10` 跳过 debuggable 检查、`0x369c` 让 setresuid 包装返回 0），不写 `/system`；重启或页缓存回收后恢复，需重跑。偏移仅适用于 `C970Z.2017-10-11`。`root-exec.sh` 会推送并运行 ptracepatch，再用 `payload`（`setgid32(0)/setuid32(0)` 后 `exec /system/bin/sh -c`）执行指定命令。

```bash
# 可先备份原 run-as 和确认设备匹配：adb -s 192.168.3.83:5555 pull /system/bin/run-as work/run-as.orig
bash scripts/build-exploit.sh            # 自动用 PATH 里的 zig 或 arm-linux-gnueabi-gcc；也可传 MOXI_ZIG=/path/to/zig
bash scripts/root-exec.sh 'id'           # 期望 uid=0(root) gid=0(root)
```

运行设备侧脚本示例：

```bash
adb -s 192.168.3.83:5555 push device/debloat.sh /data/local/tmp/debloat.sh
bash scripts/root-exec.sh 'sh /data/local/tmp/debloat.sh'
```

## 设备端 busybox 与 moxi-adb

设备 shell 缺少 `grep`/`head`/`tail`/`cp`/`strings`/`uiautomator`。`scripts/fetch-tools.sh` 会把静态 ARM32 busybox 放到 `tools/busybox-armv7l`；主机侧统一用 `scripts/moxi-adb.sh`（自动带 `-s` 与超时）：

```bash
bash scripts/fetch-tools.sh
bash scripts/moxi-adb.sh install-busybox            # push -> /data/local/tmp/busybox, chmod, 验证
bash scripts/moxi-adb.sh bsh '/data/local/tmp/busybox ls /data/local/tmp'
bash scripts/moxi-adb.sh getprop 'ro\.product'   # 主机侧 grep -E 过滤
bash scripts/moxi-adb.sh shell id                    # 普通 adb 参数透传
```

- `install-busybox` 推送并验证需 MOXI 开机后执行；主机侧脚本与假 adb 契约测试已通过。
- 在 `bsh` 里调用 applet 请显式写 `/data/local/tmp/busybox <applet>`，不要假设 busybox sh 的 standalone PATH。
- `device/*.sh` 不得调用设备缺失的 applet（契约测试会扫描）。

## 手写补丁使用与测试

- 入口：书香中国阅读页点屏幕底部中间弹出 8 项菜单：目录 / 摘记 / 读书笔记 / 进度 / 手写 / 橡皮 / 设置 / 关于。
- 读书笔记页（`ReadingNoteActivity`）右上角有「返回」按钮，复用系统返回的保存确认。
- 笔尾接触自动切橡皮，抬起恢复此前画笔/无状态；笔尖恢复正常书写。
- 设备脚本（先 `adb push device/<script>.sh /data/local/tmp/`）：

| 脚本 | 用途 |
| --- | --- |
| `probe_sys.sh` / `probe_data.sh` / `probe_handrite.sh` | 探测 props/分区、导出 launcher 数据库（需 root）、查看 Handrite 目录 |
| `check_root.sh` | 验证 uid/cap、可写 `/data` |
| `debloat.sh` | `pm disable` 16 个冗余包（可逆：`pm enable <pkg>`，`pm list packages -d` 查看） |
| `cleanup.sh` | 清理本仓库测试脚本在 `/mnt/sdcard` 与 `/data/local/tmp` 留下的文件 |
| `start_notes.sh` | 启动原厂内置笔记列表 `NotesActivity` |
| `pen_stroke.sh` / `eraser_stroke700.sh` | event2 注入笔迹/橡皮（逻辑 y≈699 安全线） |
| `eraser_stroke.sh` / `stroke_y400.sh` | event2 橡皮/笔迹（y≈400 会与「目录」页印刷横线重叠，仅作演示） |

- 坐标点击用 `python3 scripts/adb_tap.py X Y`（`--serial`/`--adb` 可覆盖；event1 映射 `rx=y, ry=825-x`）。
- 截图用 `python3 scripts/adb_screenshot.py work/screen.png --settle 1.0`：先等墨水屏局部刷新稳定，再 `screencap -p` 写设备后 `pull`，失败重试 3 次。
- 等待前台：`bash scripts/wait-foreground.sh com.cy.chineseonline 60`（轮询 `dumpsys activity activities` 的主机侧输出）。
- 设备侧命令统一用 `bash scripts/moxi-adb.sh ...`（见「设备端 busybox 与 moxi-adb」）。

## 开发与测试

```bash
python3 -m unittest discover -s tests -v
python3 -m py_compile scripts/*.py
bash -n scripts/*.sh device/*.sh
```

CI：`.github/workflows/test.yml`（push/PR）、`zizmor.yml`、`scorecard.yml`。`patches/smali.patch` 已对 C970Z 原厂 APK 反编译树验证可干净应用；smali 输出字节哈希会随目录遍历顺序变化，但指令语义一致。

## 许可与安全

MIT License（见 `LICENSE`）；漏洞私下报告见 `SECURITY.md`。本仓库不鼓励、也不包含任何厂商专有 APK 的分发。
