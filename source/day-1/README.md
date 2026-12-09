# Day 1 (source)

Day 1 lets staff import attendance, testing, support plan and class list exports, then search any
student (or open a whole class) and see everything about them in one place before the year starts.

- `day-1.html`: the whole program (HTML, CSS and JavaScript in one file). Edit this.
- `make_samples.py`: makes the made-up testing, plans and class list samples, for the same invented
  students as the attendance samples (IDs `SAM1000` to `SAM1287`). Output is the same every run.
- `sample-data/`: the made-up sample files. No real students.
- `build.py`: writes `builds/day-1/Day 1.html` (with the samples built in, compressed, for the
  "Try it with sample data" button) and `builds/day-1/Day 1 sample data.zip`.

```
python3 source/day-1/make_samples.py   # only when the samples change
python3 source/day-1/build.py
python3 tools/build.py                 # whole site + offline check
```

The `.xlsx` reader is the one from Learning Walks. Saved data uses only the keys `day-1-data` and
`day-1-settings`.
