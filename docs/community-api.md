# API of the community app

For the Android app (stories CA-01 to CA-10). Base address: `/api/`. Answers are JSON, times are
ISO 8601 with time zone.

- **No sign-in.** Warnings must reach everybody. A community account (AC-03) is optional.
- **The position of the phone is never sent.** The app finds the nearest village and joins the
  route on the phone itself.
- **Sample data.** Alerts, routes, flood zones and shelters are invented until their epics are
  built. Every answer then has `"is_sample": true`; the app must show that label.

| Story | Request | Use |
|---|---|---|
| CA-01 | `GET public/villages/` | List to choose from, with `lat` and `lng` for "nearest to me" |
| CA-01 | `PATCH auth/me/` `{"village": 6}` | Change the village of a signed-in community member |
| CA-02 | `GET community/villages/<id>/status/` | Home screen: level, message, what to do |
| CA-03 | `PUT community/devices/` | Register the phone for push alerts |
| CA-03 | `POST community/devices/remove/` `{"token"}` | No more push alerts on this phone |
| CA-04 | `GET community/villages/<id>/route/` | Safe point and walking route |
| CA-05 | `GET community/villages/<id>/` | Everything to keep on the phone |

A village of a valley that is not active gives 404: the app then asks to choose a village again.

## CA-01 Choose a village

`GET public/villages/` → a list of `{id, name, valley, district, lat, lng}`. `lat` and `lng` can be
`null`. The positions are rough, so the person always confirms the village. Keep the `id` on the
phone; after a change in the settings load the data again and call `PUT community/devices/`.

## CA-02 Alert level

```json
{
  "village": {"id": 6, "name": "Badswat", "valley": "Ghizer", "district": "Gupis-Yasin and Ghizer", "lat": 36.685, "lng": 73.596},
  "level": "watch",
  "level_name": "Watch",
  "message": "Be ready to move. The lake above your village is higher than normal.",
  "what_to_do": "Get ready to leave. Help older people and children to get ready.",
  "alert": "A-0012",
  "sent_at": "2026-12-12T10:42:00+05:00",
  "updated_at": "2026-12-26T21:05:12+05:00",
  "is_sample": true
}
```

`level` is `none`, `advisory`, `watch` or `warning`. Only an alert that an officer sent changes it;
a lake that is flagged or goes to Watch by itself does not. Show the level with colour, icon and
`level_name`. `updated_at` is the time of this answer ("Updated today at 21:05").

## CA-03 Push alerts

Register at every start of the app and when the Firebase token or the village changes:

```json
PUT community/devices/
{"token": "<Firebase token>", "village": 6, "platform": "android"}
```

201 the first time, 200 after that. Messages have **data only** (no `notification` part) and high
priority, so `onMessageReceived` runs also when the app is closed and the app builds the
full-screen alert, sound and vibration itself. All values are texts:

| Key | Example |
|---|---|
| `type` | `alert` |
| `alert`, `level`, `level_name`, `message` | `A-0012`, `watch`, `Watch`, … |
| `sent_at` | ISO time. A message can arrive late: show this time, and load the status again |
| `village_id`, `village` | `6`, `Badswat` |
| `safe_point`, `walking_minutes` | Empty when the village has no approved route |
| `advice` | `Follow the marked path. Do not cross the river.` |
| `is_test` | `true`: show the word TEST on the screen |

## CA-04 Route to the safe point

```json
{
  "safe_point": {"name": "Badswat school ground", "lat": 36.688, "lng": 73.601, "capacity": 400},
  "route": {
    "name": "Upper school path",
    "approved_on": "2026-11-20",
    "line": {"type": "LineString", "coordinates": [[73.596, 36.685], [73.601, 36.688]]},
    "distance_m": 565,
    "walking_minutes": 11,
    "minutes_available": 25
  },
  "text": "Follow the marked path. Do not cross the river.",
  "is_sample": true
}
```

`safe_point` and `route` are `null` when no plan is approved or the route would touch the flood
zone. Show `text` then. The line starts in the village; the app draws the way from the person to
the nearest point of the line. Coordinates are `[longitude, latitude]`.

## CA-05 Without internet

`GET community/villages/<id>/` gives in one answer:

| Key | Content |
|---|---|
| `village`, `status` | As in CA-01 and CA-02 |
| `evacuation` | The answer of CA-04 |
| `flood_zone` | GeoJSON polygon or `null` |
| `map_area` | `{west, south, east, north}`: the part of the map to download |

Keep the answer and its `ETag` header on the phone. When the network returns, send
`If-None-Match: <ETag>`: **304** without content means that nothing changed (only set the time of
the last update to now), **200** brings the new data. Show the offline label from the phone's own
network state. With no saved data and no internet, ask the person to connect once.
