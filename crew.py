import os
from crewai import Agent, Crew, Process, Task, LLM

def run_content_crew(topic: str, audience: str, tone: str, word_count: int, model: str):
    """Run the research → outline → writing → review → report workflow."""
    llm = LLM(model=model, temperature=0.2, api_key=os.getenv("GEMINI_API_KEY"))

    researcher = Agent(
        role="Senior Research Analyst",
        goal="Collect reliable, relevant information and identify key findings about {topic}.",
        backstory=("You are a careful research analyst. You distinguish established facts from "
                   "uncertainty, prioritize credible sources, and never invent citations."),
        llm=llm, verbose=True, allow_delegation=False,
    )
    strategist = Agent(
        role="Content Strategist",
        goal="Turn research into a logical, reader-focused article outline.",
        backstory="You organize complex topics into clear narratives and useful sections.",
        llm=llm, verbose=True, allow_delegation=False,
    )
    writer = Agent(
        role="Expert Content Writer",
        goal="Write an accurate, engaging article that meets the brief.",
        backstory="You write clearly, explain technical concepts, and avoid unsupported claims.",
        llm=llm, verbose=True, allow_delegation=False,
    )
    editor = Agent(
        role="Senior Editorial Reviewer",
        goal="Evaluate and improve factual clarity, structure, completeness, and readability.",
        backstory="You are a demanding but constructive editor. You flag claims that need verification.",
        llm=llm, verbose=True, allow_delegation=False,
    )
    reporter = Agent(
        role="Content Report Analyst",
        goal="Produce a concise final report describing the work and its findings.",
        backstory="You summarize deliverables, key takeaways, limitations, and follow-up research.",
        llm=llm, verbose=True, allow_delegation=False,
    )

    research_task = Task(
        description=(
            "Research the topic: {topic}. Intended audience: {audience}. "
            "Provide a structured research brief with background, key themes, benefits, risks, "
            "real-world examples, current debates, and 5–8 credible source URLs where possible. "
            "Do not fabricate sources or facts. Mark anything uncertain."
        ),
        expected_output="A structured research brief with key findings and source URLs.",
        agent=researcher,
    )
    outline_task = Task(
        description=(
            "Using the research brief, create a compelling article outline for {audience}. "
            "Include a title, thesis, section headings, logical flow, and points each section must cover."
        ),
        expected_output="A detailed article outline grounded in the research brief.",
        agent=strategist, context=[research_task],
    )
    writing_task = Task(
        description=(
            "Write an approximately {word_count}-word article about {topic} for {audience}. "
            "Tone: {tone}. Follow the outline and use the research brief. Include a useful introduction, "
            "clear headings, balanced analysis, conclusion, and a Sources section containing only "
            "source URLs present in the research brief. Do not claim that sources were independently verified."
        ),
        expected_output="A polished Markdown article with headings and source URLs.",
        agent=writer, context=[research_task, outline_task],
    )
    review_task = Task(
        description=(
            "Review the draft for factual support, unsupported assertions, balance, structure, "
            "grammar, audience fit, and clarity. Return: (1) score out of 10, (2) strengths, "
            "(3) issues and caveats, (4) specific corrections, and (5) the fully revised final article. "
            "Do not invent fact checks."
        ),
        expected_output="An editorial review followed by a revised final Markdown article.",
        agent=editor, context=[research_task, outline_task, writing_task],
    )
    report_task = Task(
        description=(
            "Create a final project report for the topic {topic}. Summarize the research findings, "
            "article deliverable, important caveats, and recommended next steps. "
            "Keep it readable and clearly label any limitations."
        ),
        expected_output="A concise Markdown final report.",
        agent=reporter, context=[research_task, outline_task],
    )

    crew = Crew(
        agents=[researcher, strategist, writer, editor, reporter],
        tasks=[research_task, outline_task, writing_task, review_task, report_task],
        process=Process.sequential,
        verbose=True,
    )
    result = crew.kickoff(inputs={
        "topic": topic, "audience": audience, "tone": tone, "word_count": word_count
    })

    outputs = [str(task.output.raw) if task.output else "" for task in crew.tasks]
    return {
        "research": outputs[0],
        "outline": outputs[1],
        "article": outputs[3].split("Revised final article", 1)[-1].strip() or outputs[3],
        "review": outputs[3],
        "report": outputs[4] or str(result),
    }
