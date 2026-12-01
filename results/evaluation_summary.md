# Hasil Evaluasi Strategi (dihasilkan otomatis)

Nilai = kondisi akhir setelah semua gangguan pada skenario. J lebih kecil = lebih baik.

## S0 - Kondisi normal

| Strategi | J_global_objective | C_total_cost_jt | avg_vessel_wait_h | avg_container_dwell_h | Q_on_time_rate | importer_penalty_jt | late_departures | negotiations | compliance_violations |
|---|---|---|---|---|---|---|---|---|---|
| static | 0.6536 | 352.71 | 1.25 | 4.25 | 1.0 | 0.0 | 1 | 0 | 0 |
| local | 0.8936 | 407.73 | 1.0 | 9.11 | 0.87 | 75.65 | 0 | 0 | 0 |
| collaborative | 0.6621 | 356.61 | 1.25 | 4.35 | 1.0 | 0.0 | 1 | 1 | 0 |

## S1 - Cuaca buruk: V001 terlambat ±4 jam

| Strategi | J_global_objective | C_total_cost_jt | avg_vessel_wait_h | avg_container_dwell_h | Q_on_time_rate | importer_penalty_jt | late_departures | negotiations | compliance_violations |
|---|---|---|---|---|---|---|---|---|---|
| static | 0.7744 | 400.03 | 1.92 | 5.31 | 1.0 | 0.0 | 3 | 0 | 0 |
| local | 0.8348 | 378.19 | 0.58 | 9.01 | 0.891 | 44.18 | 1 | 0 | 0 |
| collaborative | 0.6314 | 314.56 | 0.42 | 5.94 | 1.0 | 0.0 | 0 | 2 | 0 |

## S2 - Dokumen susulan V002 (SHP-003) lengkap

| Strategi | J_global_objective | C_total_cost_jt | avg_vessel_wait_h | avg_container_dwell_h | Q_on_time_rate | importer_penalty_jt | late_departures | negotiations | compliance_violations |
|---|---|---|---|---|---|---|---|---|---|
| static | 0.5536 | 352.71 | 1.25 | 4.25 | 1.0 | 0.0 | 1 | 0 | 0 |
| local | 0.7173 | 371.6 | 1.0 | 8.46 | 0.935 | 42.75 | 0 | 0 | 0 |
| collaborative | 0.4898 | 311.35 | 0.33 | 4.91 | 1.0 | 0.0 | 0 | 2 | 0 |

## S3 - Crane B1 rusak (produktivitas 34%)

| Strategi | J_global_objective | C_total_cost_jt | avg_vessel_wait_h | avg_container_dwell_h | Q_on_time_rate | importer_penalty_jt | late_departures | negotiations | compliance_violations |
|---|---|---|---|---|---|---|---|---|---|
| static | 0.9391 | 549.86 | 2.5 | 3.68 | 1.0 | 0.0 | 3 | 0 | 0 |
| local | 1.001 | 523.88 | 1.42 | 7.46 | 0.935 | 44.7 | 2 | 0 | 0 |
| collaborative | 0.8732 | 514.87 | 2.42 | 3.18 | 1.0 | 0.0 | 1 | 2 | 0 |

## S4 - Banjir tol Bekasi-Cikarang

| Strategi | J_global_objective | C_total_cost_jt | avg_vessel_wait_h | avg_container_dwell_h | Q_on_time_rate | importer_penalty_jt | late_departures | negotiations | compliance_violations |
|---|---|---|---|---|---|---|---|---|---|
| static | 0.829 | 387.0 | 1.25 | 8.01 | 0.957 | 16.32 | 1 | 0 | 0 |
| local | 0.8831 | 388.3 | 1.0 | 9.44 | 0.826 | 51.68 | 0 | 0 | 0 |
| collaborative | 0.7831 | 371.07 | 1.25 | 7.4 | 1.0 | 0.0 | 1 | 1 | 0 |

## S5 - 4 truk ditarik 09:00-19:00

| Strategi | J_global_objective | C_total_cost_jt | avg_vessel_wait_h | avg_container_dwell_h | Q_on_time_rate | importer_penalty_jt | late_departures | negotiations | compliance_violations |
|---|---|---|---|---|---|---|---|---|---|
| static | 0.8925 | 408.79 | 1.25 | 8.65 | 0.826 | 35.94 | 1 | 0 | 0 |
| local | 0.9152 | 415.01 | 1.0 | 9.53 | 0.891 | 80.25 | 0 | 0 | 0 |
| collaborative | 0.793 | 372.76 | 1.25 | 7.63 | 1.0 | 0.0 | 1 | 1 | 0 |

## S6 - Nota intelijen Bea Cukai (HS 8542 China)

| Strategi | J_global_objective | C_total_cost_jt | avg_vessel_wait_h | avg_container_dwell_h | Q_on_time_rate | importer_penalty_jt | late_departures | negotiations | compliance_violations |
|---|---|---|---|---|---|---|---|---|---|
| static | 1.0325 | 614.72 | 1.25 | 4.94 | 0.935 | 258.25 | 1 | 0 | 0 |
| local | 0.8751 | 380.43 | 1.0 | 9.71 | 0.891 | 44.5 | 0 | 0 | 0 |
| collaborative | 0.6733 | 358.2 | 1.25 | 4.62 | 1.0 | 0.0 | 1 | 1 | 0 |

## S7 - Hari kacau (cuaca + dokumen + crane + banjir)

| Strategi | J_global_objective | C_total_cost_jt | avg_vessel_wait_h | avg_container_dwell_h | Q_on_time_rate | importer_penalty_jt | late_departures | negotiations | compliance_violations |
|---|---|---|---|---|---|---|---|---|---|
| static | 1.5284 | 893.95 | 3.0 | 9.05 | 0.652 | 239.47 | 3 | 0 | 0 |
| local | 1.6009 | 1023.96 | 1.5 | 7.72 | 0.717 | 504.3 | 2 | 0 | 0 |
| collaborative | 1.0414 | 583.38 | 1.08 | 8.85 | 0.674 | 85.37 | 1 | 2 | 0 |

## S8 - V001 terlambat + negosiasi alot -> mediasi Control Center

| Strategi | J_global_objective | C_total_cost_jt | avg_vessel_wait_h | avg_container_dwell_h | Q_on_time_rate | importer_penalty_jt | late_departures | negotiations | compliance_violations |
|---|---|---|---|---|---|---|---|---|---|
| static | 0.7744 | 400.03 | 1.92 | 5.31 | 1.0 | 0.0 | 3 | 0 | 0 |
| local | 0.8348 | 378.19 | 0.58 | 9.01 | 0.891 | 44.18 | 1 | 0 | 0 |
| collaborative | 0.6314 | 314.56 | 0.42 | 5.94 | 1.0 | 0.0 | 0 | 2 | 0 |

## Keterangan strategi

- **static**: Tanpa adaptasi: rencana awal dibekukan, gangguan ditangani FCFS (baseline non-agentic)
- **local**: Local enterprise intelligence: tiap perusahaan re-optimasi untuk dirinya sendiri, tanpa negosiasi/berbagi prioritas
- **collaborative**: Global ecosystem intelligence: objektif ekosistem, negosiasi A2A, mediasi, berbagi prioritas