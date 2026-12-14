# South African fuel prices (ROOIVONK feed)

`prices.json` holds the official South African fuel prices per month: 50 ppm diesel (wholesale),
petrol 93 and petrol 95, for the coast and inland. The ROOIVONK Tank Command app downloads it.

- Prices change on the **first Wednesday of every month**.
- A GitHub Action runs three times a day. It reads the Minister's statement on
  [gov.za](https://www.gov.za/news/media-statements), takes the change in cents per litre for each
  product, adds it to the previous month's prices and commits the new month.
- If a month is still missing on or after its first Wednesday, the run fails and GitHub emails the owner.
- The app uses a month from its `effective` date, so prices published a few days early switch over on
  the right day.

Pump prices for diesel differ a little from the wholesale figure, and some areas (magisterial zones)
differ slightly from the coast/inland figures. Source data: Department of Mineral and Petroleum
Resources statements, published on gov.za.
