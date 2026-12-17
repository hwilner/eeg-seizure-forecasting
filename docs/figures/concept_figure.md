# Concept Figure — Seizure Forecasting with Foundation Encoders

> **Note.** The committed concept figure is [`01-concept-schematic.png`](01-concept-schematic.png) in this folder — a generated scientific illustration of the frozen-encoder pipeline and the warning timeline. This file keeps the editable pipeline specification of that pipeline, including the SPH and SOP bands and the three evaluation outputs; it is **not** a rendering of the committed raster, which shows the pipeline and a single forecast horizon.

```mermaid
flowchart LR
    A["Continuous clinical EEG<br/>(TUSZ, >3,000 seizures)"] --> B["Preprocessing & windowing<br/>inherited from the companion benchmark"]
    B --> C["Frozen foundation encoder<br/>pretrained on 60k+ TUEG<br/>recordings (companion benchmark)"]
    C --> D["Forecasting head<br/>temporal convolution / attention"]
    D --> E{"Event-based scoring"}
    subgraph TL["Warning timeline"]
        W["warning issued"] --> SPH["SPH: buffer before window<br/>(no-man's land)"] --> SOP["SOP: window in which<br/>seizure must begin"] --> SZ["seizure onset"]
    end
    D -.produces warnings on.-> TL
    E --> F["Sensitivity at fixed<br/>false-alarms/hour"]
    E --> G["Warning-to-onset<br/>latency (minutes)"]
    E --> H["Leave-patient-out<br/>robustness"]
```
