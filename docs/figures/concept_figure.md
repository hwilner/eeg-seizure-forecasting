# Concept Figure — Paper 2: Seizure Forecasting with Foundation Encoders

*(Binary figure placeholder: the generated 1536x1024 PNG concept figure could not be
committed because the available GitHub tooling only supports text content. This file
provides a faithful Mermaid rendering of the same pipeline. FigForge/NeurIPS-style
layout: continuous TUSZ EEG -> Paper 1 preprocessing -> frozen foundation encoder ->
forecasting head -> SPH/SOP warning timeline -> event-based evaluation.)*

```mermaid
flowchart LR
    A["Continuous clinical EEG<br/>(TUSZ, >3,000 seizures)"] --> B["Preprocessing & windowing<br/>inherited from Paper 1"]
    B --> C["Frozen foundation encoder<br/>pretrained on 60k+ TUEG<br/>recordings (Paper 1)"]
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
