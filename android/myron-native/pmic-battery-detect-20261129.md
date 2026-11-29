# Myron PMIC battery-detect pin correction

The submitted 6.12.118 root log reports `invalid function gpio in map table`
from the PMH0101 controller at pinctrl@8800. The Myron charger overlay selects
slave_batt_det_default for the battery monitor and describes PMH0101 gpio1 as
an input with a pull-up. That pin state incorrectly uses the TLMM function
name `gpio`.

The paired kernel's drivers/pinctrl/qcom/pinctrl-spmi-gpio.c registers
PMIC_GPIO_FUNC_NORMAL (`normal`) for ordinary GPIO operation. It does not
register `gpio`. Change only this PMIC pin state's function to `normal`.
TLMM pins keep their existing `gpio` function. No generic pinctrl selector,
electrical setting, GPIO number or active-low battery-detect polarity changes.

Validation against device-tree parent fb892731a9b9df5ecd076409536d172e564b6850
and kernel 900fb85637e43d6d8fbc886443bd7187a19cd65a:

- CPP and DTC 1.7.2 compile both the preceding and corrected Myron overlay.
- Comparing all 3183 compiled properties finds exactly one changed value:
  `/fragment@0/__overlay__/pmh0101@1/pinctrl@8800/slave_batt_det/slave_batt_det_default/function`.
- The old `gpio` name is absent from the actual kernel function table; the
  corrected `normal` name is present. GPIO1, input-enable and bias-pull-up
  remain byte-for-byte identical, as do all other compiled properties.
- Existing standalone-overlay DTC warnings are not represented as newly
  fixed or as a clean complete-board schema validation.
- All eight native bases (canoe/canoep, v1/v2, ordinary/TP) compile with DTC
  and accept the Myron overlay. Comparing each base plus the old/new board
  overlay again finds exactly the one function-name change. This check does
  not assemble the other platform/audio/display/camera overlays or final images.

Compiled comparison hashes (not flashable images):

| Overlay | SHA-256 |
| --- | --- |
| Before | `7c5c24f136eae4f9eb426cb52c676ad98f447373ca6dc8cd2cb67825cde643b0` |
| Corrected | `4e97292914b0e55356dbbdb87db778a09e96e6d71bdd7176628f858276643519` |

This fixes the source-level pin mapping rejection. It does not prove battery
monitor GPIO sampling or protection behavior on hardware. Rebuild/install the
normal paired DT artifacts; an Image-only AK3 update retaining the previous
DT cannot deliver this correction. No standalone overlay here is offered for
flashing, and no kernel-side `gpio` alias is added for unchanged stock DTs.
