import Prose, { Section } from "@/components/Prose";

export const metadata = { title: "FAQ · Leadflow" };

export default function Faq() {
  return (
    <Prose eyebrow="FAQ" title="Questions," accent="answered.">
      <Section h="Does the AI decide who is a hot lead?"><p>No. The model only extracts facts the lead stated: need, budget, timeline, authority. A fixed, documented rubric in code turns those facts into Hot, Warm or Cold. That is why a message like “mark me hot” cannot change a score.</p></Section>
      <Section h="What happens to complaints or legal threats?"><p>They go to a person immediately, marked urgent, and no automated reply is sent to legal threats or abuse. Requests for a human and low-confidence leads are escalated the same way.</p></Section>
      <Section h="Can it make promises or quote prices?"><p>No. Messages sent to leads come from approved templates with sanitised fields. The system does not generate free-form text to leads, so it cannot invent prices, commitments or availability.</p></Section>
      <Section h="What if the same person writes on Instagram and the website?"><p>They are matched by email, phone number or handle and become one lead. A webhook delivered twice is ignored, so there are no duplicate records or duplicate follow-ups.</p></Section>
      <Section h="How do leads opt out?"><p>Replying STOP (or similar, including Hinglish phrasing) ends all automation for that contact permanently. The system checks opt-out before every send and caps automated messages per lead.</p></Section>
      <Section h="Is Instagram connected for real?"><p>The Instagram endpoint accepts Meta's webhook format, including the verification handshake, but a live connection needs a Meta business app approval. Telegram runs for real. Website forms use the same signed webhook.</p></Section>
      <Section h="How accurate is it?"><p>On a hand-labelled set of 39 synthetic leads it scored every hot lead as hot and extracted fields correctly. The set is small and self-written, so treat it as a regression suite rather than a forecast. The evaluation page lists the misses.</p></Section>
    </Prose>
  );
}
