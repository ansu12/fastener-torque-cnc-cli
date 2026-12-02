# Fastener Torque & CNC Speeds-Feeds CLI (`torque_cnc_cli`)

Zero-dependency Python command-line engineering calculator implementing **ISO 898-1 / SAE J429** bolt torque-tension physics, **60-degree internal thread tap drill** sizing, and **DIN 6584 / Radial Chip Thinning (HEM)** milling speeds and feeds.

> **Interactive Web Calculators & 970+ Precomputed Reference Charts:**
> - **Full Engineering Reference:** [TorqueAndFeed.com](https://torqueandfeed.com/)
> - **Master Bolt Torque Chart (Metric & SAE):** [Bolt Torque Directory](https://torqueandfeed.com/torque/)
> - **CNC Speeds & Feeds Matrix (15 Materials × 17 Diameters):** [CNC Speeds & Feeds Hub](https://torqueandfeed.com/speeds-feeds/)
> - **Wet vs. Dry Bolt Torque (K-Factor Guide):** [K-Factor Engineering Guide](https://torqueandfeed.com/guides/wet-vs-dry-bolt-torque-k-factor-guide/)
> - **Tap Drill 75% vs. 50% Engagement Guide:** [Tap Drill Engineering Guide](https://torqueandfeed.com/guides/tap-drill-percentage-of-thread-75-vs-50-guide/)
> - **Radial Chip Thinning Math (HEM):** [Radial Chip Thinning Guide](https://torqueandfeed.com/guides/radial-chip-thinning-high-efficiency-milling-math/)

---

## Key Equations

1. **ISO 898-1 Tensile Stress Area & Clamp Torque:**
   - $A_s = \frac{\pi}{4}(d - 0.9382\,P)^2$
   - $F_p = A_s \cdot S_p$ and $F_i = 0.75\,F_p$
   - $T_{\text{N}\cdot\text{m}} = \frac{K \cdot d_{\text{mm}} \cdot F_i}{1000}$

2. **Radial Chip Thinning Multiplier (`ae < 0.5 D`):**
   - $\text{CTF} = \frac{1}{\sqrt{1 - \left(1 - \frac{2\,a_e}{D}\right)^2}}$
   - $F = \text{RPM} \times z \times (f_z \cdot \text{CTF})$

---

## Verified Quick-Reference Metric Chart (75% Proof Load)

| Metric Size | Tensile Area $A_s$ | Class 8.8 Dry ($K=0.20$) | Class 10.9 Dry ($K=0.20$) | Class 10.9 Oiled ($K=0.15$) | Class 12.9 Dry ($K=0.20$) | 75% Tap Drill |
|---|---:|---:|---:|---:|---:|---:|
| **M6 x 1.0** | 20.123 mm² | 10.87 Nm | 15.03 Nm | 11.27 Nm | 17.57 Nm | 5.0 mm |
| **M8 x 1.25** | 36.608 mm² | 26.36 Nm | 36.46 Nm | 27.35 Nm | 42.61 Nm | 6.8 mm |
| **M10 x 1.5** | 57.989 mm² | 52.19 Nm | 72.20 Nm | 54.15 Nm | 84.37 Nm | 8.5 mm |
| **M12 x 1.75** | 84.266 mm² | 91.01 Nm | 125.89 Nm | 94.42 Nm | 147.13 Nm | 10.2 mm |

*(Standard 25% torque reduction applies when lubricating fasteners from dry $K=0.20$ to light machine oil $K=0.15$.)*

---

## CLI Usage

Requires Python 3.9+ (zero third-party packages).

```bash
# 1. Calculate M12 x 1.75 Class 10.9 tightening torque (dry K=0.20)
python torque_cnc_cli.py torque --diameter 12 --pitch 1.75 --grade class-10-9 --k-factor 0.20

# 2. Calculate 75% tap drill for M12 x 1.75
python torque_cnc_cli.py tap --diameter 12 --pitch 1.75 --engagement 75

# 3. Calculate 6061-T6 Aluminum 10mm 3-Flute profiling setup (25% WOC = 2.5mm, 1.5D ap = 15mm)
python torque_cnc_cli.py cnc --vc 650 --diameter 10 --flutes 3 --fz 0.0473 --ae 2.5 --ap 15 --kc 700

# 4. Lookup wrench, Allen key, tap drill & normal clearance hole (Metric / SAE)
python torque_cnc_cli.py wrench m12

# 5. Check actual thread engagement % and min engagement depth for a measured drill bit
python torque_cnc_cli.py engage --diameter 10 --pitch 1.5 --drill 8.5

# 6. Convert torque units cleanly
python torque_cnc_cli.py convert --value 100 --unit ft-lbs
```

### Run Unit Tests

```bash
python -m unittest test_cli.py -v
```

---

## License

MIT — see [LICENSE](LICENSE).
