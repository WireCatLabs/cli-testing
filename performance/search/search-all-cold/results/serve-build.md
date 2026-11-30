# Index build during serve: raw output of serve-build.ts

cli-core `37a673765` (main, before) and the same commit with #3522's idle-work fix (after). Synthetic bench stores,
seed 42. Each `serve` run lasted 12 s; the first request went out about 1.9 s after the server was ready.

## build, scale 4 (v81 647 MB, 400,400 messages, 80,300 mail)

```text
v82 {"openMs":451,"upkeepMs":10015,"slices":63,"longestSliceMs":908,"processMs":10908,"version":82}
v81 {"openMs":1151,"upkeepMs":10002,"slices":66,"longestSliceMs":525,"processMs":11607,"version":82}
v82 {"openMs":472,"upkeepMs":10098,"slices":67,"longestSliceMs":858,"processMs":11026,"version":82}
v81 {"openMs":1118,"upkeepMs":10047,"slices":75,"longestSliceMs":526,"processMs":11594,"version":82}
```

## build, scale 12 (v81 1,909 MB, 1,200,400 messages, 240,300 mail)

```text
v82 {"openMs":865,"upkeepMs":10072,"slices":39,"longestSliceMs":1961,"processMs":11465,"version":82}
v81 {"openMs":2424,"upkeepMs":10044,"slices":45,"longestSliceMs":959,"processMs":13152,"version":82}
v82 {"openMs":822,"upkeepMs":10075,"slices":39,"longestSliceMs":2024,"processMs":11503,"version":82}
v81 {"openMs":2306,"upkeepMs":10078,"slices":43,"longestSliceMs":970,"processMs":12742,"version":82}
```

## serve, scale 12, before (main `37a673765`)

The summary line, then the first three requests.

```text
== before --v82 #1
{"mode":"v82","requests":15,"failed":0,"p50":372,"p95":1386,"max":1386,"versionAtEnd":82}
{"sentAt":1897,"ms":1386,"code":0,"version":82,"query":"ana"}
{"sentAt":3547,"ms":447,"code":0,"version":82,"query":"mar"}
{"sentAt":4257,"ms":366,"code":0,"version":82,"query":"inf"}
== before  #1
{"mode":"v81","requests":13,"failed":0,"p50":339,"p95":2823,"max":2823,"versionAtEnd":82}
{"sentAt":1948,"ms":2823,"code":0,"version":81,"query":"ana"}
{"sentAt":5034,"ms":437,"code":0,"version":82,"query":"mar"}
{"sentAt":5734,"ms":339,"code":0,"version":82,"query":"inf"}
== before --elsewhere #1
{"mode":"v81, built in another process","requests":11,"failed":0,"p50":408,"p95":3709,"max":3709,"versionAtEnd":82,"elsewhereBuild":{"startedAt":1834,"endedAt":14282}}
{"sentAt":2145,"ms":3709,"code":0,"version":81,"query":"ana"}
{"sentAt":6108,"ms":463,"code":0,"version":82,"query":"mar"}
{"sentAt":6827,"ms":376,"code":0,"version":82,"query":"inf"}
== before --v82 #2
{"mode":"v82","requests":16,"failed":0,"p50":399,"p95":1238,"max":1238,"versionAtEnd":82}
{"sentAt":1822,"ms":1238,"code":0,"version":82,"query":"ana"}
{"sentAt":3315,"ms":435,"code":0,"version":82,"query":"mar"}
{"sentAt":4004,"ms":340,"code":0,"version":82,"query":"inf"}
== before  #2
{"mode":"v81","requests":13,"failed":0,"p50":358,"p95":2893,"max":2893,"versionAtEnd":82}
{"sentAt":2134,"ms":2893,"code":0,"version":81,"query":"ana"}
{"sentAt":5281,"ms":441,"code":0,"version":82,"query":"mar"}
{"sentAt":5979,"ms":358,"code":0,"version":82,"query":"inf"}
== before --elsewhere #2
{"mode":"v81, built in another process","requests":12,"failed":0,"p50":436,"p95":2783,"max":2783,"versionAtEnd":82,"elsewhereBuild":{"startedAt":1865,"endedAt":14459}}
{"sentAt":2175,"ms":2783,"code":0,"version":81,"query":"ana"}
{"sentAt":5212,"ms":578,"code":0,"version":82,"query":"mar"}
{"sentAt":6044,"ms":414,"code":0,"version":82,"query":"inf"}
```

## serve, scale 12, after

```text
== after --v82 #1
{"mode":"v82","requests":12,"failed":0,"p50":485,"p95":2073,"max":2073,"versionAtEnd":82}
{"sentAt":1889,"ms":2073,"code":0,"version":82,"query":"ana"}
{"sentAt":4224,"ms":842,"code":0,"version":82,"query":"mar"}
{"sentAt":5325,"ms":480,"code":0,"version":82,"query":"inf"}
== after  #1
{"mode":"v81","requests":15,"failed":0,"p50":431,"p95":623,"max":623,"versionAtEnd":81}
{"sentAt":1910,"ms":623,"code":0,"version":81,"query":"ana"}
{"sentAt":2788,"ms":431,"code":0,"version":81,"query":"mar"}
{"sentAt":3474,"ms":501,"code":0,"version":81,"query":"inf"}
== after --elsewhere #1
{"mode":"v81, built in another process","requests":15,"failed":0,"p50":408,"p95":736,"max":736,"versionAtEnd":82,"elsewhereBuild":{"startedAt":1542,"endedAt":14883}}
{"sentAt":1853,"ms":736,"code":0,"version":81,"query":"ana"}
{"sentAt":2851,"ms":408,"code":0,"version":81,"query":"mar"}
{"sentAt":3520,"ms":338,"code":0,"version":81,"query":"inf"}
== after --v82 #2
{"mode":"v82","requests":15,"failed":0,"p50":429,"p95":1254,"max":1254,"versionAtEnd":82}
{"sentAt":1843,"ms":1254,"code":0,"version":82,"query":"ana"}
{"sentAt":3360,"ms":552,"code":0,"version":82,"query":"mar"}
{"sentAt":4167,"ms":402,"code":0,"version":82,"query":"inf"}
== after  #2
{"mode":"v81","requests":15,"failed":0,"p50":412,"p95":673,"max":673,"versionAtEnd":81}
{"sentAt":1866,"ms":673,"code":0,"version":81,"query":"ana"}
{"sentAt":2801,"ms":412,"code":0,"version":81,"query":"mar"}
{"sentAt":3467,"ms":432,"code":0,"version":81,"query":"inf"}
== after --elsewhere #2
{"mode":"v81, built in another process","requests":15,"failed":0,"p50":435,"p95":803,"max":803,"versionAtEnd":82,"elsewhereBuild":{"startedAt":1594,"endedAt":14789}}
{"sentAt":1898,"ms":803,"code":0,"version":81,"query":"ana"}
{"sentAt":2962,"ms":548,"code":0,"version":81,"query":"mar"}
{"sentAt":3770,"ms":396,"code":0,"version":82,"query":"inf"}
```
