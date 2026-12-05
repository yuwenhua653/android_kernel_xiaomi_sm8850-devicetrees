#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Compare a final Nezha DTB with the matching merged China OS4.0.7 factory DTB."""
import argparse
import runpy
from pathlib import Path

helpers = runpy.run_path(str(Path(__file__).with_name("prepare-nezha-display.py")))
cells = helpers["cells"]
SPECIFIERS = {
    "dmas": "#dma-cells", "clocks": "#clock-cells", "assigned-clocks": "#clock-cells",
    "resets": "#reset-cells", "gpios": "#gpio-cells", "phys": "#phy-cells",
    "power-domains": "#power-domain-cells", "interconnects": "#interconnect-cells",
    "iommus": "#iommu-cells", "interrupts-extended": "#interrupt-cells",
    "thermal-sensors": "#thermal-sensor-cells", "cooling-device": "#cooling-cells",
    "mboxes": "#mbox-cells", "io-channels": "#io-channel-cells", "msi-parent": "#msi-cells",
    "qcom,smem-states": "#qcom,smem-state-cells",
    "qcom,irq-gpio": "#gpio-cells", "btb_gpio": "#gpio-cells", "mos-ctrl-gpio": "#gpio-cells",
}
PHANDLES = {
    "remote-endpoint", "operating-points-v2", "interrupt-parent", "memory-region", "qcom,qmp",
    "nvmem-cells", "nvmem", "msi-parent", "extcon", "qcom,wcd_usbss", "trip",
    "qcom,disp_crm-crmc", "qcom,dp-aux-switch", "qcom,dp-pll", "qcom,ext-disp",
    "connectors", "qcom,dsi-default-panel", "qcom,dsi-phy", "qcom,dsi-ctrl", "qcom,panel-supply-entries",
    "usb-controller", "soccp_controller", "pll_codes_region", "qcom,mdp", "qcom,sde-soccp-controller",
    "usb-repeater", "qcom,iommu-group", "cpu", "cpus", "cpu-idle-states", "next-level-cache", "shared-ice-cfg",
}
# Optional IP blocks must have the same path set, including their absence.
GROUPS = {
    "UFS": ("qcom,ufshc", "qcom,ufs-phy-qmp-v4-canoe"),
    "PMIC/keys": ("gpio-keys", "qcom,pmk8350-pwrkey", "qcom,pmk8350-resin",
                  "qcom,pmk8350-rtc", "qcom,regulator-ocp-notifier"),
    "USB": ("qcom,ucsi-glink", "usb-c-connector", "qcom,pmic-eusb2-repeater"),
    "GPU": ("qcom,kgsl-3d0", "qcom,kgsl-smmu-v2"),
    "display": ("qcom,sde-kms", "qcom,dp-display", "qcom,msm-hw-fence", "qcom,msm-hdcp",
                "qcom,sde-cesta", "qcom,dp-pll-3nm-v1", "qcom,smmu_sde_sec", "qcom,smmu_sde_unsec",
                "qcom,dsi-ctrl-hw-v2.10", "qcom,dsi-phy-v7.2", "qcom,ipclite", "qcom,msm-ext-disp",
                "qcom,msm-ext-disp-audio-codec-rx", "qcom,dsi-display"),
    "IPA": ("qcom,ipa", "qcom,rmnet-ipa3", "qcom,smem_mailbox"),
    "MSS": ("qcom,canoe-modem-pas",),
    "DSP": ("qcom,fastrpc",),
    "video": ("qcom,canoe-vidc", "qcom,canoe-vidc-v2", "qcom,canoe-vidc-v3", "qcom,msm-cvp", "qcom,msm-mmrm"),
    "idle": ("qcom,lpm-cluster-dev",),
    "thermal": (),
    "IR": ("ir-spi",),
    "UWB": ("qcom,spi-cnss",),
    "ToF": ("st,stmvl53l5",),
}
# The China Canoe board contains these ten panels. Its factory SoC base also
# contains unrelated reference panels, including simulation targets.
CANOE_PANELS = (
    "dsi_nt37801_amoled_fhd_plus_cmd",
    "dsi_p1_42_02_0a_dsc_cmd", "dsi_p1_42_02_0a_p10_dsc_cmd", "dsi_p1_42_02_0a_p11_dsc_cmd",
    "dsi_p1_42_0d_0b_dsc_cmd", "dsi_p1_42_0d_0b_p10_dsc_cmd", "dsi_p1_42_0d_0b_p11_dsc_cmd",
    "dsi_p1_42_0d_0b_p12_dsc_cmd", "dsi_p1_42_0d_0b_p2_dsc_cmd", "dsi_p1_42_0d_0b_p21_dsc_cmd",
)
LABELS = {
    "MSS": ("mpss_mem", "q6_mpss_dtb_mem", "system_cma", "dsm_partition_1_mem", "dsm_partition_2_mem"),
    "display": ("dispcc",),
    "USB": ("usb0", "wcd_usbss", "eusb2_phy0", "usb_qmp_dp_phy"),
    "thermal": ("pmk8850_vadc", "thermal_zones"),
    "IR": ("qupv3_se0_spi_mosi_active", "qupv3_se0_spi_sleep", "ls_gpio_active", "ls_gpio_sleep"),
    "UWB": ("qupv3_se17_spi", "qupv3_se17_i2c", "qupv3_se17_spi_mosi_active",
            "qupv3_se17_spi_miso_active", "qupv3_se17_spi_clk_active", "qupv3_se17_spi_cs_active",
            "qupv3_se17_spi_sleep", "qupv3_se17_spi_cs_sleep"),
    "ToF": ("L1F", "L16B", "L18B", "mi_se14_spi_miso_active", "mi_se14_spi_mosi_active",
            "mi_se14_spi_clk_active", "mi_tof_se14_spi_cs_active", "mi_qupv3_se14_spi_sleep",
            "mi_qupv3_se14_spi_cs_sleep"),
}


class Tree:
    def __init__(self, path):
        self.nodes = helpers["read_nodes"](path.read_bytes())
        if "/__fixups__" in self.nodes or "/__symbols__" not in self.nodes:
            raise ValueError(f"{path}: a merged DTB with symbols is required")
        self.handles = {cells(props["phandle"])[0]: key for key, props in self.nodes.items()
                        if "phandle" in props}
        self.labels = {key: value[:-1].decode() for key, value in self.nodes["/__symbols__"].items()}
        self.compat = {}
        for key, props in self.nodes.items():
            for name in props.get("compatible", b"").rstrip(b"\0").split(b"\0"):
                self.compat.setdefault(name.decode(), set()).add(key)

    def enabled(self, path):
        while path:
            if self.nodes[path].get("status", b"ok\0") not in (b"ok\0", b"okay\0"):
                return False
            path = path.rpartition("/")[0]
        return True

    def value(self, path, key, value):
        if key == "status":
            return value.replace(b"okay\0", b"ok\0")
        kind = SPECIFIERS.get(key)
        if key.endswith("-gpios"):
            kind = "#gpio-cells"
        if not (kind or key in ("iommu-addresses", "qcom,altmode-dev") or key in PHANDLES or key.endswith("-supply") or
                (key.startswith("pinctrl-") and key[8:].isdigit())):
            return value
        data = cells(value)
        result = []
        i = 0
        while i < len(data):
            # OF phandle arrays can have an empty entry (e.g. the last GPU clock).
            if data[i] == 0 and key == "clocks":
                result.append(None)
                i += 1
                continue
            target = self.handles.get(data[i])
            if target is None:
                raise ValueError(f"{path}:{key} has an unresolved phandle at cell {i}")
            count = cells(self.nodes[target][kind])[0] if kind else 0
            if key == "qcom,altmode-dev":
                count = 1
            if key == "iommu-addresses":
                count = sum(self.bus_cells(target, prop) for prop in ("#address-cells", "#size-cells"))
            if i + 1 + count > len(data):
                raise ValueError(f"{path}:{key} has a truncated {target} specifier")
            result.append((target, tuple(data[i + 1:i + 1 + count])))
            i += 1 + count
        return tuple(result)

    def bus_cells(self, path, prop):
        while path != "/":
            path = path.rpartition("/")[0] or "/"
            if prop in self.nodes[path]:
                return cells(self.nodes[path][prop])[0]
        raise ValueError(f"missing {prop} for IOMMU address specifier")

    # SE14 also has a separate factory satellite device at CS1. Compare the bus
    # wiring and its SPI/I2C/I3C mux without making CS1 part of ToF validation.
    def selected(self, group):
        roots = {path for compatible in GROUPS[group] for path in self.compat.get(compatible, ())}
        roots.update(self.labels[name] for name in LABELS.get(group, ()))
        paths = {path for root in roots for path in self.nodes if path == root or path.startswith(root + "/")}
        if group == "display" and self.compat.get("qcom,dsi-display"):
            board_panels = {self.labels[name] for name in CANOE_PANELS}
            controller = self.labels["mdss_mdp"]
            other_panels = {path for path in paths if path.rpartition("/")[0] == controller and
                            "qcom,mdss-dsi-panel-name" in self.nodes[path] and path not in board_panels}
            paths = {path for path in paths if not any(path == panel or path.startswith(panel + "/")
                                                        for panel in other_panels)}
        if group == "ToF":
            paths.update(self.labels[name] for name in ("qupv3_se14_spi", "qupv3_se14_i2c", "i3c3"))
        if group == "IR":
            paths.add(self.labels["qupv3_se0_spi"])
        return paths


# These board parameters are present with the charging policy gated. The
# three data-only nodes have no status in the factory or the source tree.
CHARGING_POLICY = """mca_buckchg_jeita_tmp_para mca_strategy_buckchg_class mca_strategy_quick_charge
mca_quick_charge_batt_para_gbl mca_strategy_basic_wireless_class
mca_strategy_quick_wireless_class mca_quick_wireless_batt_para_gbl
mca_strategy_wireless_revchg_class connector_antiburn mca_bmd mca_path_control mca_lpd_detect
mca_vbat_ovp_mon mca_ibat_ocp_mon smart_charge mca_business_battery mca_business_charger
mca_business_misc""".split()


def compare_charging_policy(ref, actual):
    paths = ["/soc/" + name for name in CHARGING_POLICY]
    for label in ("slave_batt_det_default", "anti_burn_mos_ctrl_default"):
        paths.append(ref.labels[label])
        if actual.labels[label] != ref.labels[label]:
            raise ValueError(f"charging pin path mismatch: {label}")
    n = 0
    for path in paths:
        left, right = ref.nodes[path], actual.nodes[path]
        keys = lambda node: set(node) - {"phandle", "linux,phandle"}
        if keys(left) != keys(right):
            raise ValueError(f"charging property set differs at {path}")
        for key in keys(left):
            expected = ref.value(path, key, left[key])
            if key == "status":
                expected = b"disabled\0"
            if actual.value(path, key, right[key]) != expected:
                raise ValueError(f"charging value or reference differs at {path}:{key}")
            n += 1
    return n


def compare_tlmm(ref, actual):
    """Check the board override that protects MMIO reads at gpiochip registration."""
    path = ref.labels["tlmm"]
    if actual.labels.get("tlmm") != path or not actual.enabled(path):
        raise ValueError("TLMM: missing or disabled controller")
    left, right = ref.nodes[path], actual.nodes[path]
    for key in ("compatible", "reg", "gpio-controller"):
        if key not in left or left[key] != right.get(key):
            raise ValueError(f"TLMM: missing or mismatched {key}")
    key = "qcom,gpios-reserved"
    expected = cells(left.get(key, b""))
    # Reject a bare SoC reference even if both inputs inherited the same list.
    if not set(range(28, 32)).issubset(expected) or 120 in expected:
        raise ValueError("TLMM: reference lacks the Nezha board override")
    observed = cells(right.get(key, b""))
    if observed != expected:
        raise ValueError(f"TLMM: {key} expected {expected}, got {observed}")
    return len(observed)


def check_mss_layout(tree):
    """Check PAS indices as well as the board-specific P1 physical ranges."""
    path = tree.labels["modem_pas"]
    refs = tree.value(path, "memory-region", tree.nodes[path]["memory-region"])
    if tuple(name for name, args in refs) != tuple(tree.labels[k] for k in LABELS["MSS"]):
        raise ValueError("MSS: unexpected PAS memory-region order")
    for name, start, size in (("mpss_mem", 0x8aa00000, 0x0e100000),
                              ("dsm_partition_1_mem", 0x85000000, 0x04f00000),
                              ("dsm_partition_2_mem", 0x89f00000, 0x00100000)):
        props = tree.nodes[tree.labels[name]]
        if (cells(props.get("reg", b"")) != [0, start, 0, size]
                or "no-map" not in props or "reusable" in props):
            raise ValueError(f"MSS: invalid Nezha OS4.0.7 reservation for {name}")


def compare(ref, actual):
    for key in ("qcom,msm-id", "qcom,board-id"):
        if ref.nodes["/"].get(key) != actual.nodes["/"].get(key):
            raise ValueError(f"root {key} mismatch")
    checked = {"TLMM reserved GPIOs": compare_tlmm(ref, actual)}
    check_mss_layout(ref)
    check_mss_layout(actual)
    for group in GROUPS:
        paths = ref.selected(group)
        other = actual.selected(group)
        if paths != other:
            raise ValueError(f"{group}: node set differs: {sorted(paths ^ other)[:8]}")
        if not paths and group != "IPA":
            raise ValueError(f"{group}: no reference hardware")
        properties = 0
        for path in sorted(paths):
            if ref.enabled(path) != actual.enabled(path):
                raise ValueError(f"{group}: effective status at {path}")
            left, right = ref.nodes[path], actual.nodes[path]
            for key in sorted(left.keys() | right.keys()):
                if key in ("phandle", "linux,phandle"):
                    continue
                if key not in left or key not in right:
                    raise ValueError(f"{group}: missing property at {path}:{key}")
                expected = ref.value(path, key, left[key])
                if group == "ToF" and path == ref.labels["qupv3_se14_spi"] and key == "pinctrl-0":
                    satellite_cs = ref.labels.get("bd_qupv3_se14_spi_cs_active")
                    expected = tuple(entry for entry in expected if entry[0] != satellite_cs)
                if (group == "ToF" and key == "pins" and
                    path.rpartition("/")[0] == ref.labels["mi_qupv3_se14_spi_cs_sleep"]):
                    expected = b"\0".join(pin for pin in expected.split(b"\0") if pin != b"gpio13")
                if expected != actual.value(path, key, right[key]):
                    raise ValueError(f"{group}: property differs at {path}:{key}")
                properties += 1
        checked[group] = properties
    checked["charging policy"] = compare_charging_policy(ref, actual)
    return checked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stock", type=Path)
    parser.add_argument("final", type=Path, nargs="+")
    args = parser.parse_args()
    ref = Tree(args.stock)
    for path in args.final:
        stats = compare(ref, Tree(path))
        print(f"PASS {path.name}: " + ", ".join(f"{name}={count}" for name, count in stats.items()))


if __name__ == "__main__":
    main()
