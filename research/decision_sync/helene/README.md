# Hurricane Helene source addition

The knowledge base now includes two kinds of NCDOT evidence:

- `knowledge_base/ncdot_hurricane_helene_special_alert_history_2024.pdf`: NCDOT's dated DriveNC Special Alert history, 27 September–11 December 2024. The archive gives historical advisory wording and dates. It also warns that some closures were not listed on DriveNC while affected areas could not report, so a missing incident record does not establish an open road.
- `knowledge_base/ncdot_hurricane_helene_incident_history_2024.md`: searchable rendering of 1,612 records returned by the NCDOT TIMS Incidents History ArcGIS layer for `EventName LIKE '%Helene%'`, retrieved 8 December 2026.
- `source_docs/ncdot_helene_incident_history_snapshot_2026-12-08.json`: raw JSON attributes for the same paginated query, with geometry omitted.

The archive's `StartDateTime` and `EndDateTime` fields are preserved as source timestamps and labeled accordingly. Do not score `EndDateTime` as an expected reopening time. Keep any estimated reopening from a dated advisory separate from a confirmed reopening; require an explicit dated confirmation for the latter. The NCDOT advisory-history PDF is a chronology of special alerts, not a substitute for row-level DriveNC advisories. Row-level advisory collection and label review remain future evaluation work.

## Sources

- [NCDOT Hurricane Helene Special Alert history](https://www.ncdot.gov/TIMS/Helene%20Special%20Alerts%20and%20Affected%20Areas%20Final_.pdf)
- [NCDOT TIMS Incidents History layer](https://services.arcgis.com/NuWFvHYDMVmmxMeM/ArcGIS/rest/services/NCDOT_TIMSIncidentsHistory/FeatureServer/0)
- [NCDOT TIMS web service documentation](https://tims.ncdot.gov/tims/V2/webservices)
