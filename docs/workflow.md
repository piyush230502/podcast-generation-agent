# LangGraph Workflow

The graph is built in backend/controllers/graph/workflow.py. The controller supplies an LLM and initial state, streams graph events, and then hands the final draft to the audio controller.

## Graph topology

    podcast_outline
          |
    research_plan <------------------------+
          |                                |
    research_agent                         |
       |       |                           |
       |       +-- search again -----------+
       |
    generate_script
       |              |
       | done         | critique
       v              v
      END       perform_critique
                       |
                 research_critique
                       |
                 research_agent

The graph has six nodes: podcast_outline, research_plan, research_agent, generate_script, perform_critique, and research_critique. Entry is podcast_outline. The two conditional routers are should_continue_tools and should_continue.

## State passed between nodes

AgentState is a TypedDict declared in backend/schemas/state.py. Its fields are:

| Field | Purpose |
| --- | --- |
| task | User topic |
| outline | Outline text |
| queries | Search queries accumulated by planning nodes |
| content | Research tool result text |
| tool_calls | Prior model tool-call messages |
| search_count | Research-agent invocation counter |
| max_searches | Research loop threshold |
| draft | Current script draft |
| critique | Current critique text |
| revision_number | Script-generation counter |
| max_revisions | Script-generation threshold |

Each request starts with revision_number 1, search_count 0, empty content, queries, and tool_calls, and request values for the two thresholds.

## Node behavior

1. podcast_outline loads podcast_outline.md and asks the selected LLM for an outline.
2. research_plan loads research_plan.md, includes prior queries, and appends a new query.
3. research_agent loads research_task.md, asks the LLM to select bound research tools, invokes the LangGraph ToolNode, adds ToolMessage text to content, and increments search_count. Registered tools are ArXiv, PubMed, and Wikipedia.
4. generate_script loads writer.md, supplies current research and critique, writes a two-host draft, resets search_count to zero, and increments revision_number.
5. perform_critique loads critique.md and stores feedback for the current draft.
6. research_critique loads research_critique.md and appends a targeted follow-up query. The graph then returns to research_agent; the next script-generation pass uses updated evidence and critique.

Prompt templates live in backend/utils/prompts/templates/. backend/utils/prompts/loader.py provides raw template loading and prompt builders, while graph nodes currently load and format the Markdown templates directly.

## Router thresholds

should_continue_tools routes to generate_script only when search_count > max_searches. Since search_count begins at zero and increases once per research_agent node execution, a configured value N permits N+1 research-agent rounds before writing. A round may contain more than one model tool call.

should_continue routes to END when revision_number > max_revisions. The initial value is one, and each generate_script pass increments it after producing a draft. As a result, max_revisions currently controls the total number of draft generations represented by the counter, including the first draft. The controller reports revision_number minus one as revisions_completed.

These comparisons describe the code's current behavior, including the strict greater-than checks.

## Audio generation after graph completion

The graph returns the final state; audio generation is performed by backend/controllers/audio_controller.py rather than by graph nodes.

1. parse_podcast_script removes blank lines, speaker labels, standalone bracketed or parenthesized directions, and markdown headings. Remaining lines are assigned alternating voices by index.
2. The selected TTS provider synthesizes each line. The async audio controller gathers per-line synthesis tasks concurrently; the sync controller synthesizes in sequence.
3. stitch_audio_segments joins the audio clips with 200 ms padding and exports mp3 or wav. Temporary part clips are removed after stitching.
4. If Cloudinary upload is enabled and configured, the final audio is uploaded. The local final file remains available either way.

## Retries and checkpointer

Graph nodes are registered with LangGraph RetryPolicy(max_attempts=3, backoff_factor=1.5). Several model and research calls also use Tenacity retry helpers. The async retry helper uses a module-level semaphore with a limit of five concurrent calls.

The storage module provides MongoDB and MemorySaver factories, including an async factory. The current graph builder calls get_checkpointer() regardless of whether it registers sync or async node functions.

