# Experiment record

All times below are Pacific local time in December 2026. These are selected
observations supplied by the operator, not a complete log or controlled RF
survey.

## Initial problem

The experimental GT-AXE16000 and a separate GT-AX11000 Pro repeatedly fell
from 160 to 80 MHz on DFS blocks. The production AP's non-DFS 80 MHz channel
and UNII-4 configuration were stable. A nearby ASUS AP was usually observed
at 160 MHz but later captured at 80 MHz and back at 160 MHz; this established
that its apparent stability was partly due to recovery. Its exact model and
recovery implementation remain unknown.

The stock target's `acs_cli2 dump dfsr` returned "DFS Reentry is disabled"
even though DFS reentry-related NVRAM settings were enabled. ACS timer logs
selected 160 MHz candidates repeatedly while the operating chanspec stayed
at 80 MHz. Connecting a confirmed 160 MHz-capable client did not restore
160 MHz during the trial. These findings apply to the tested firmware and
configuration, not all ASUS devices.

## Confirmed milestones

| Date/time | Observation |
| --- | --- |
| Dec 25 22:06:24 | Both radios reported FCC-1 and fell to 48/80 and 161/80. |
| Dec 26 08:46–08:47 | Manual driver-managed move restored eth8 to 100/160; stock had remained at 80 MHz overnight. |
| Dec 27 20:09:56 | eth8 reported FCC-5 and fell from 104/160 to 161/80. A dispatch guard bug prevented the first request. A corrected retry verified ISM at 21:24:01. |
| Dec 27 21:51 | Both radios fell to 80 MHz. Restoration was verified at 22:28:36 and 22:31:33. |
| Dec 28 06:50:03–05 | Both radios reported FCC-1. Native restored eth8 at 07:26:47 and eth7 at 07:29:49 after cooldown, both first attempts. |
| Dec 28 10:00 | Native v1.5.1 deployed with SSID-independent identity and robust stop handling. |
| Dec 30 12:42:29 | eth8 reported FCC-5; eth7 stayed 60/160. |
| Dec 30 13:18:00 / 13:19:30 | Native request accepted on first attempt; verified eth8 100/160 ISM approximately 37 minutes after detection. |

The final Dec 30 event shows end-to-end native recovery under v1.5.1. The
comparison AP's lower block was observed at 80 MHz roughly 110 minutes on the
same day, but the observations were on different blocks and cannot establish
a relative performance advantage.

## Radar evidence

Multiple dual-radio FCC-1 events recorded closely matching raw interval
clusters around 15175 or 14754 with short pulse-width values and low FM.
This supports a repeatable signal pattern, but the driver's internal units
were not verified. FCC-5 classifications were also observed. Some FCC-5
records retained arrays identical to an earlier FCC-1 report, so the raw
arrays cannot reliably identify a new pulse type without corroboration.
Do not infer a particular transmitter, source location, holiday schedule,
or actual radar identity from these classifications alone.

## Open questions

- Client disruption at fallback versus background CAC restoration.
- Long-term frequency and burstiness of DFS events beyond this short sample.
- Stock firmware conditions that prevent automatic reentry.
- Broader hardware/configuration support with safe initial probing.
