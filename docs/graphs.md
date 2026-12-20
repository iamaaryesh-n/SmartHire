## Resume extraction graph

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	extract(extract)
	verify(verify)
	finalize(finalize)
	__end__([<p>__end__</p>]):::last
	__start__ --> extract;
	extract --> verify;
	verify -.-> extract;
	verify -.-> finalize;
	finalize --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc

```

## Job ranking graph

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	extract_job(extract_job)
	extract_resumes(extract_resumes)
	score(score)
	summarize(summarize)
	__end__([<p>__end__</p>]):::last
	__start__ --> extract_job;
	extract_job --> extract_resumes;
	extract_resumes --> score;
	score -. &nbsp;done&nbsp; .-> __end__;
	score -.-> summarize;
	summarize --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc

```
