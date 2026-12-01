# Data Provenance & Synthetic Dataset Inventory

## 1. Provenance Statement & Compliance
In compliance with **Rule 6 of the Kaya AI Grand Challenge**:
* All data in this repository is strictly **100% synthetic** or sourced from open, public engineering specifications.
* **Zero Confidential Client Data:** No proprietary drawings, subcontractor quotes, or confidential data center documents are included.
* Every synthetic dataset was generated programmatically or authored using standardized IEEE, NEMA, CSI MasterFormat, and industry-standard commercial procurement templates.

## 2. Dataset Generation Methodology
Synthetic procurement packages were constructed with deliberate, realistic failure modes and edge cases:
1. **Spec & Submittal Packages (`data/submittals/`):**
   - Public reference specifications: CSI MasterFormat Division 26 (Electrical) — Switchboards, Medium Voltage Transformers, and Packaged Chiller Plants.
   - Ground truth submittals engineered with intentional compliance traps: enclosure rating mismatches (NEMA 3R vs NEMA 1), busbar material deviations (copper vs aluminum), and missing short-circuit withstand ratings (kAIC).
2. **Subcontractor Bid Sets (`data/bids/`):**
   - 3 to 4 competing subcontractor quotes per package (e.g. Electrical Switchgear Installation, Chilled Water Piping).
   - Seeded traps: hidden footnotes excluding crane rigging, unit mismatches (linear feet vs lump sum), unstated sales tax, and freight FOB terms.
3. **Project Schedule & PO Logs (`data/schedules/`):**
   - Project schedules (Primavera P6 / MS Project export format) tracking critical-path milestones (Substation Energization, Early Equipment Arrival).
   - Purchase order logs with vendor manufacturing lead times, transit buffers, and site laydown availability dates.

## 3. Directory Layout & Dataset Inventory
* `data/specs/`:
  - `spec_01_switchboard.txt`: 4000A Switchboard (NEMA 3R, copper bus, 65 kAIC).
  - `spec_02_transformer.txt`: 2500 kVA Transformer (FR3 bio-fluid, copper winding).
  - `spec_03_chiller.txt`: 500-Ton Chiller (0.55 kW/Ton, VFD drive required).
  - `spec_04_generator.txt`: 2000 kW Generator (Tier 4, 48-hr sub-base fuel tank).
  - `spec_05_ups.txt`: 1000 kVA UPS (Lithium LFP batteries, 15-min runtime).
  - `spec_06_ats.txt`: 4000A 4-pole Bypass-Isolation ATS (100 kAIC 3-cycle).
* `data/submittals/`:
  - `submittal_01_compliant.txt`: Eaton Pow-R-Line C (100% compliant with spec 01).
  - `submittal_02_deviating.txt`: Volt-Corp Board (Planted deviations: NEMA 1 enclosure, aluminum bus).
  - `submittal_03_transformer_deviates.txt`: Phoenix Unit (Planted deviations: 2000 kVA, aluminum winding, mineral oil).
  - `submittal_04_chiller_deviates.txt`: Arctic Systems (Planted deviation: 0.62 kW/Ton; Planted omission: VFD excluded).
  - `submittal_05_generator_deviates.txt`: Titan Standby (Planted deviation: 24-hr fuel tank instead of 48-hr).
  - `submittal_06_ups_deviates.txt`: Quantum-1000 (Planted deviations: VRLA lead-acid instead of LFP, 8-min runtime).
  - `submittal_07_ats_compliant.txt`: ASCO 7000 Series (100% compliant with spec 06).
* `data/bids/`: Subcontractor bid response spreadsheets and proposals.
* `data/schedules/`: Project critical path milestone schedules and PO delivery records.
