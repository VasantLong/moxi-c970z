# AGENTS.md

MOXI C970Z（墨水屏阅读器）的手写补丁、临时 root 与设备调试工具集。设备事实、使用步骤与脚本清单以 `README.md` 为准；跨项目诊断与待验证假设在私有 KB `~/projects/pi-sync/knowledge-base/infrastructure/moxi-c970z-*.md`。

## 命令

```bash
python3 -m unittest discover -s tests -v   # 契约测试（15 例）
python3 -m py_compile scripts/*.py
bash -n scripts/*.sh device/*.sh
bash scripts/fetch-tools.sh                # 首次约 2 分钟（agent 调用传 timeout ≥180s）；含 busybox-armv7l
bash scripts/build-patched-apk.sh          # work/ca_launcher.apk -> work/ca_launcher-patched.apk
bash scripts/install-patched-apk.sh        # 约 50–70s
bash scripts/build-exploit.sh && bash scripts/root-exec.sh 'id'
```

## 不要让它漂移的契约

- 仓库不提交原厂 APK、打补丁 APK、JRE、`tools/`、`work/` 或反编译 smali 树（已 `.gitignore`）；产物只留在本地。
- 不要对补丁 APK 再跑 `zipalign` / `apksigner` / 重签名：Master Key 依赖「首个同名条目被运行时读取、最后一个原签名条目被校验」与原 `META-INF`。
- `patches/smali.patch` 与 `ptracepatch` 偏移（`0x2f10`、`0x369c`）只适用 `C970Z.2017-10-11` 构建；换构建需重新核对。
- 设备 shell 极简（无 `grep`/`head`/`tail`/`cp`/`strings`/`uiautomator`）：过滤一律放主机侧；`device/*.sh` 不调用这些 applet（`tests/test_device_tools.py` 扫描防回归）。
- adb 长操作默认超时 180s（`MOXI_ADB_TIMEOUT`）；`adb pull` / `install` 调用给足超时。
- 修改 `patches/smali.patch` 或 `scripts/build_patched_apk.py` 后跑单测；改设备行为需真机验证并同步 `README.md`。
- 文档分工：`README.md` 给使用者看（怎么用、组件表、构建步骤）；本文件给改它的 agent 看；`exploit/README.md` 只讲未采用实验。
