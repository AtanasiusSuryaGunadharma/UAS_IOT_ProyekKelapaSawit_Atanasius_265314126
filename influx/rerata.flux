option task = {name: "pks-mean-1m", every: 1m, offset: 10s}

from(bucket: "pks_raw")
  |> range(start: -10m)
  |> filter(fn: (r) => r._measurement == "sensor" and r._field == "value")
  |> aggregateWindow(every: 1m, fn: mean, createEmpty: false)
  |> to(bucket: "pks_1m", org: "pks")
