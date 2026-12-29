import asyncio
from dataclasses import dataclass


@dataclass(frozen=True)
class Frame:
    sequence: int
    end_ms: int


async def capture(queue):
    for number in range(1, 4):
        await queue.put(Frame(number, number * 20))
    await queue.put(None)


async def transcribe(queue, final_text):
    last = 0
    while (frame := await queue.get()) is not None:
        if frame.sequence != last + 1:
            raise ValueError("audio frame sequence has a gap")
        last = frame.sequence
    assert last == 3
    final_text.set_result("Who signs off on Saturday entry?")


async def form_phrases(final_text, phrases, first_played, events):
    question = await final_text
    assert question == "Who signs off on Saturday entry?"
    events.append("final user text")
    await phrases.put("The site access manager.")
    # Hold the later phrase so the test can observe early playout.
    await first_played.wait()
    await phrases.put("That is revision W10.")
    events.append("model finished")
    await phrases.put(None)


async def synthesize(phrases, audio):
    while (phrase := await phrases.get()) is not None:
        # One prepared playout event stands in for a sequence of audio frames.
        await audio.put(phrase)
    await audio.put(None)


async def playout(audio, first_played, events):
    phrases = []
    while (phrase := await audio.get()) is not None:
        phrases.append(phrase)
        if len(phrases) == 1:
            events.append("first phrase played")
            first_played.set()
    return phrases


async def main():
    incoming, phrases, audio = (asyncio.Queue(maxsize=1) for _ in range(3))
    final_text = asyncio.get_running_loop().create_future()
    first_played = asyncio.Event()
    events = []
    async with asyncio.timeout(2):
        async with asyncio.TaskGroup() as group:
            group.create_task(capture(incoming))
            group.create_task(transcribe(incoming, final_text))
            group.create_task(form_phrases(final_text, phrases, first_played, events))
            group.create_task(synthesize(phrases, audio))
            listener = group.create_task(playout(audio, first_played, events))

    assert listener.result() == ["The site access manager.", "That is revision W10."]
    assert events == ["final user text", "first phrase played", "model finished"]
    print(" -> ".join(events))


if __name__ == "__main__":
    asyncio.run(main())
