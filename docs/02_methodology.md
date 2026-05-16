# Methodology

This document explains each analysis step in plain language and ties it back to the research ideas behind the project.

## 1. Convert packets into analysis-friendly signals

Raw packets are not directly suitable for FFT or STFT. The first step is to create signal-like representations from them.

### Aggregate representation

Each pcap is converted into a regularly sampled time series, usually packet count per bin and byte count per bin. This follows the packet-count signal idea from the time-frequency analysis paper, where the signal is defined by counting arrivals in fixed intervals.

### Flow representation

Each bidirectional flow is converted into a packet-length sequence. The project uses signed lengths so direction is encoded as positive or negative, which helps preserve some interaction structure before the FFT step.

## 2. FFT on aggregate signals

The FFT converts the time series into a frequency-domain description. In this context, frequency means how quickly the count changes over time, not the packet rate itself.

A low-frequency-heavy spectrum means the signal changes slowly, while sharper peaks indicate repeating timing patterns. This is valuable for distinguishing quiet background activity from periodic media traffic or bursty user interactions.

## 3. STFT spectrograms

The STFT applies FFT over many sliding windows instead of once over the whole capture. This preserves temporal localization and makes it possible to see when specific periodic or burst patterns occur.

The project uses a Hamming window and overlap because the reference paper highlights the importance of window type and overlap for practical traffic analysis.

### Optional frequency filtering

Before STFT, the time series can be filtered to remove unwanted frequency components. This is useful when you know certain frequency ranges contain noise or are not relevant to your analysis. The project supports Butterworth, Chebyshev I/II, Bessel, and Elliptic filter types with lowpass, highpass, bandpass, and bandstop modes. Filtering uses zero-phase filtering (filtfilt) to avoid phase distortion.

## 4. LaFFT flow fingerprints

The LaFFT method takes the first fixed number of packet lengths from a flow, zero-pads shorter flows, applies FFT, and keeps magnitude and phase from the first half of the spectrum. The result is a same-length feature vector for every flow, even when flow lengths differ.

The method matters here because Teams traffic is encrypted, so packet size and timing structure are among the few readily available features. LaFFT argues that magnitude and phase together improve discrimination, and that low-frequency bins often matter most.

## 5. DWT descriptors

Wavelet decomposition splits a signal into coarse and fine sub-bands, which is useful for non-stationary traffic. The comparative DWT paper reports that DWT can be effective because it captures transient structure while staying compact enough for ML workflows.

In this project, DWT is used mainly as auxiliary summary information rather than the primary classifier.

## 6. Random Forest classification

The project trains a Random Forest on LaFFT features when enough flows are available. This aligns with the LaFFT paper, which found that the features are strongly non-linear and that Random Forest clearly outperformed linear alternatives.

The classification stage is intentionally exploratory. Its role is to show whether the flow-level frequency fingerprints carry enough structure to separate the capture classes.
