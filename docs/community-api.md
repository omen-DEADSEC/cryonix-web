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
| AC-03 | `accounts/community/…` | Sign up, and sign in again, with a phone code |
| CA-01 | `GET public/villages/` | List to choose from, with `lat` and `lng` for "nearest to me" |
| CA-01 | `PATCH auth/me/` `{"village": 6}` | Change the village of a signed-in community member |
| CA-02 | `GET community/villages/<id>/status/` | Home screen: level, message, what to do |
| CA-03 | `PUT community/devices/` | Register the phone for push alerts |
| CA-03 | `POST community/devices/remove/` `{"token"}` | No more push alerts on this phone |
| CA-04 | `GET community/villages/<id>/route/` | Safe point and walking route |
| CA-05 | `GET community/villages/<id>/` | Everything to keep on the phone |
| CA-06 | `GET community/villages/<id>/shelters/` | Shelters near the village with free places |
| CA-07 | `status/`, `alerts/` and push | The All clear |
| CA-08 | `GET community/villages/<id>/lakes/` | The lakes above the village in simple words |
| CA-09 | – | The safety guide is part of the app, so that it opens without internet |
| CA-10 | `GET community/villages/<id>/alerts/` | Past alerts of the village |

A village of a valley that is not active gives 404: the app then asks to choose a village again.

## AC-03 Community account

| Step | Sign up | Sign in again (new phone, or the sign-in ended) |
|---|---|---|
| 1 | `GET accounts/community/consent/` → `{version, text}`; show it | – |
| 2 | `POST accounts/community/send-code/` `{"phone", "consent_accepted": true, "consent_version"}` | `POST accounts/community/sign-in/code/` `{"phone"}` |
| 3 | `POST accounts/community/sign-up/` `{"phone", "code", "village", "consent_accepted": true, "consent_version"}` | `POST accounts/community/sign-in/` `{"phone", "code"}` |

Step 2 answers 202, or 429 with `Retry-After` when the last code is less than a minute old. The
code is valid for a few minutes (`valid_minutes`) and for 5 tries. Step 3 answers 201 (sign up) or
200 (sign in) with `{token, user}`. Send `Authorization: Token <token>` after that; it
ends after 30 days. Each phone has its own token: `POST auth/sign-out/` ends only this one.

Step 2 gives the same answer for every number, so nobody can test whether a number has an account.
The owner of the phone learns it in step 3, after the right code. Then the answer is 400 with a text
for the person and `reason` for the app:

| `reason` | Text in | What the app does |
|---|---|---|
| `wrong_code` | `code` | Let the person try again, or ask for a new code |
| `has_account` (sign up) | `phone` | Send the same phone and code to `sign-in/`; no second SMS |
| `no_account` (sign in) | `phone` | Go to consent and village, then send the same code to `sign-up/` |
| `blocked` | `phone` | Show the text; the number belongs to a switched-off or a staff account |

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

`level` is `none`, `advisory`, `watch`, `warning` or `all_clear` (CA-07). With several active alerts
the highest one is shown. Only an alert that an officer sent changes it;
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
| `type` | `alert`, or `all_clear` (CA-07) |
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
| `shelters`, `lakes`, `alerts` | The `results` of CA-06, CA-08 and CA-10 |

Keep the answer and its `ETag` header on the phone. When the network returns, send
`If-None-Match: <ETag>`: **304** without content means that nothing changed (only set the time of
the last update to now), **200** brings the new data. Show the offline label from the phone's own
network state. With no saved data and no internet, ask the person to connect once.

## CA-06 Shelters

`GET community/villages/<id>/shelters/` → `{"results": [...], "is_sample": true}`, the nearest first:

```json
{
  "code": "S-01", "name": "Badswat school ground", "lat": 36.688, "lng": 73.601,
  "status": "open", "capacity": 400, "people_inside": 64, "free_places": 336,
  "facilities": ["Drinking water", "Toilets", "First aid"],
  "is_counted_now": true, "is_safe_point": true,
  "distance_m": 565, "walking_minutes": 11,
  "next_shelter": {"code": "S-02", "name": "Immit jamatkhana hill", "free_places": 10}
}
```

- `status` is `open`, `filling` or `full`. The limit for "filling" is on the Settings page.
- `is_counted_now: false`: the counter at the door is silent. Say that the numbers can be old.
- `walking_minutes` is known only for the safe point, where a route is approved. For the others it
  is `null` and `distance_m` is a straight line: write "about 10 km away", not a walking time.
- `next_shelter`: where to go when this one is full ("If this shelter fills, go to …"), or `null`.

## CA-07 All clear

When an officer closes the alert, `status/` answers with `level: "all_clear"`, the message, and in
`sent_at` the time of the All clear. It replaces the alert for 3 days, or until a new one is
sent; then `level` is `none` again and the All clear stays in the history. After the person
taps "Back to home", the app may hide it: remember the `alert` code on the phone.

The push message has `type: "all_clear"` and the keys `alert`, `level`, `level_name`, `message`,
`sent_at`, `village_id`, `village`, `advice`, `is_test`. Show it as a normal notification.

## CA-08 Lakes above the village

```json
{
  "results": [
    {"name": "Badswat upper lake", "level": "advisory", "level_name": "Advisory",
     "text": "Higher than its past maximum. It is being watched.",
     "updated_at": "2026-12-22T10:40:00+05:00", "is_directly_above": true}
  ],
  "text": "Levels are checked at every satellite pass, about every 5 days.",
  "is_sample": true
}
```

`level` is `baseline`, `advisory`, `watch` or `warning`. This is the level of
the lake, not an alert for the village. Always show `level_name` and `text`, not a word of your own: a
lake at `baseline` is "Normal", but "Being checked" while the authorities look at a change. `is_directly_above: false` means that no lake is known
right above this village: the title is then "Lakes in your valley".

## CA-10 Past alerts

`GET community/villages/<id>/alerts/` → `{"results": [...], "is_sample": true}`, the newest first. Each
row has `alert`, `level`, `level_name`, `message`, `what_to_do`, `sent_at`, `valley` and `lake`. The
All clear is a row of its own with `level: "all_clear"` and the same `alert` code. An empty list
means that the village never got an alert.
