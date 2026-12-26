# Dishwasher recorder

An AppDaemon app that saves every change of the dishwasher's power and tags each run by its length:
short (about 1 h), normal (about 2 h) or eco (about 4 h). It sends no messages. Plain Python, nothing to install.

Settings: see `config.yaml.example`. In `data_dir` it writes

- `disher-YYYYMMDD.log`: the readings, one file a day, in the same format as `data/raw`.
- `run_tags.csv`: one line per run, half an hour after it ended. `whole` is `no` when readings may be missing
  (a restart, the plug was away, a full disk), so leave those runs out when you learn from the data.
  A wrong `kind` can be corrected by hand. Delete the file to have it made again from the day files.

The files show when somebody is at home. Keep them out of public places.

`first_half_hour.py` tells the programme from when the water is heated in the first 30 minutes. No app uses it yet.

`tag_runs.py` does the tagging and also runs alone: `python3 tag_runs.py ../../data/raw > ../../data/run_tags.csv`

| Line in the log | Meaning |
|---|---|
| `[REC001]` | recording has started |
| `[REC002]` | a reading can't be written, said once until it works again |
| `[REC003]` | the plug gives no reading |
| `[REC004]` | `run_tags.csv` or a day file can't be read, said once |
| `[REC005]` | a run has been tagged |
