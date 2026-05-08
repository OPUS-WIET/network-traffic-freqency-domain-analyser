# Live Mode Enhancements

## Overview

The live capture mode has been enhanced to provide the same comprehensive analysis as batch processing, with additional features for real-time monitoring.

## New Features

### 1. Complete Output Parity

Live mode now generates all the same outputs as batch processing:

- **Visualizations** (HTML):
  - Time series plots
  - FFT spectrum plots
  - STFT spectrograms
  - Complete dashboard

- **Data Tables** (CSV):
  - Time series data
  - FFT spectrum data
  - All synchronized and timestamped

### 2. Fixed-Duration Spectrograms
### Fixed-Duration Spectrograms
The `--spectrogram-duration-sec` parameter maintains a constant X-axis length:

```bash
teams-freq live --interface eth0 --spectrogram-duration-sec 120
```

**Rolling Window Behavior:**
- **At start (t=0)**: Shows **-120s to 0s** (all blank/zero-filled)
- **At t=60s**: Shows **-60s to 60s** (half blank, half real data)
- **At t=120s**: Shows **0s to 120s** (fully filled)
- **At t=240s**: Shows **120s to 240s** (old data scrolls out)

**Benefits:**
- **True rolling window** - always shows most recent data
- **Real elapsed time** - X-axis shows actual time elapsed since capture start
- **Zero-filled beginning** - starts with blank data at negative times
- **Real data fills from left** - packets appear and move right
- **Consistent size** - maintains same dimensions throughout
- **Clear time labeling** - shows actual elapsed time ranges

### 3. Convenient Scripts

Three scripts are provided for easy use:

1. **Continuous Capture**
   ```bash
   sudo ./run_live_flex.sh [duration] [interface] [args...]
   ```

2. **Timed Capture**
   ```bash
   sudo ./run_live_timeout_flex.sh [duration] [interface] [args...]
   ```

3. **Direct CLI**
   ```bash
   sudo-teams-freq live [args...]
   ```

## Usage Examples

### Basic Live Monitoring
```bash
sudo ./run_live_flex.sh 300 eno1
```
- 5 minutes of monitoring
- Default 300-second window
- All visualizations and data tables

### Fixed-Duration with Custom Settings
```bash
sudo ./run_live_flex.sh 600 eth0 \
  --spectrogram-duration-sec 120 \
  --update-interval 10 \
  --stft-window 512
```
- 10 minutes of capture
- 2-minute sliding window
- Updates every 10 seconds
- High-resolution STFT

### Zero-Filled Warm-Up
```bash
sudo ./run_live_timeout_flex.sh 120 wlan0 \
  --spectrogram-duration-sec 60
```
- 2 minutes of capture with 60-second rolling window
- **At start**: Shows **-60s to 0s** (all blank)
- **At t=30s**: Shows **-30s to 30s** (half blank, half real data)
- **At t=60s**: Shows **0s to 60s** (fully filled)
- **At t=120s**: Shows **60s to 120s** (old data scrolls out)
- Clear visualization of packet arrival timing as data fills from left

## Technical Details

### Zero-Filled Warm-Up Algorithm

1. Calculate window start time: `current_time - spectrogram_duration_sec`
2. Find first real packet timestamp
3. If gap exists, create empty bins with:
   - `packet_count = 0`
   - `byte_count = 0`
   - Timestamps covering the gap
4. Concatenate empty + real data
5. Result: Full-duration spectrogram from first update

### Memory Management

- Sliding window prevents unbounded growth
- Old packets automatically discarded
- Memory proportional to window size
- Efficient even at high packet rates

## Integration with Existing Workflow

The enhanced live mode integrates seamlessly:

- Same CLI structure as batch mode
- Same output format and location
- Same visualization style
- Additional live-specific parameters

### Migration

Existing scripts continue to work. To use new features:

```bash
# Old way (still works)
sudo-teams-freq live --interface eth0

# New way with enhancements
sudo-teams-freq live --interface eth0 --spectrogram-duration-sec 120
```

## Best Practices

### Window Size Selection

| Use Case | Recommended Duration |
|----------|---------------------|
| Real-time monitoring | 30-60 seconds |
| Trend analysis | 120-300 seconds |
| Long-term patterns | 300-600 seconds |

### Update Interval

| Window Size | Recommended Interval |
|-------------|---------------------|
| 30-60s | 1-2 seconds |
| 120-300s | 2-5 seconds |
| 300-600s | 5-10 seconds |

### Visualization

- Use `--spec-scale-mode log` for wide frequency ranges
- Rolling window ensures consistent X-axis size
- Zero-filled beginning at negative times
- **True rolling window** - time range slides forward (e.g., -120s to 0s → 0s to 120s → 120s to 240s)
- Real data fills from left, older data scrolls out right
- Clear time labeling shows actual window ranges
- All plots update simultaneously with rolling window

## Troubleshooting

### No Packets Captured

- Verify interface name: `ip link show`
- Check for network activity
- Try different interface
- Verify sudo permissions

### Spectrogram Not Full Duration

- Ensure `--spectrogram-duration-sec` is set
- Check for sufficient packet capture time
- Verify window size is reasonable for traffic rate

### Performance Issues

- Increase update interval
- Reduce STFT window size
- Use shorter spectrogram duration
- Check system resources

## Future Enhancements

Potential improvements:
- Auto-scale window based on traffic patterns
- Adaptive STFT parameters
- Real-time alerts and thresholds
- WebSocket for live browser updates
- Multiple interface support

---

**Status**: ✅ Fully implemented and tested
**Date**: 2024-04-28
**Version**: 1.0