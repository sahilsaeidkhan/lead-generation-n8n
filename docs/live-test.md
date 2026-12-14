# Field test · 14 December 2026

The test used n8n 1.123.5 with an 8 km radius. In Zürich the HTTP node queried the Swiss Overpass instance at https://overpass.osm.ch/api/interpreter with a cap of ten results per category. The default server denied access from the test environment.

For Greater Noida I used two sample nodes from a partial [Geofabrik Central Zone extract](https://download.geofabrik.de/asia/india/central-zone.html) dated 13 December. These samples test filtering and repeat handling. They do not measure city coverage.

| Location | Category | First fetch | Usable | Appended | Added on repeat |
| --- | --- | ---: | ---: | ---: | ---: |
| Zürich | Dentist | 10 | 6 | 6 | 0 |
| Zürich | Gym | 10 | 7 | 7 | 0 |
| Greater Noida | Dentist | 1 | 1 | 1 | 0 |
| Greater Noida | Gym | 1 | 0 | 0 | 0 |

## What was verified

A temporary adapter replaced the two Sheets nodes in the test copy. It supplied a snapshot read from Google Sheets and waited for the connected Google account to append and read back each new batch. The final sheet contained 14 unique rows, eight email fields and seven phone fields. No contact details or sheet IDs are included here.

The first pass extracted a form validation example as an email. I added a placeholder filter, replayed the actual HTML and corrected that test cell to the practice address listed on the page. I also added the example to the automated test fixture. No emails were sent to leads. Inbox deliverability was not tested.

The production export still uses the original endpoint and native Google Sheets nodes. Test those with your own n8n OAuth connection and a permitted endpoint before enabling the schedule. The Swiss endpoint covers Switzerland only.

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under ODbL.
