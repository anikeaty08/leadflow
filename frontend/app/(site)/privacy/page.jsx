import Prose, { Section } from "@/components/Prose";

export const metadata = { title: "Privacy · Leadflow" };

export default function Privacy() {
  return (
    <Prose eyebrow="Privacy" title="Your data," accent="handled carefully.">
      <p className="muted">Leadflow is a demonstration project. This page describes how the system handles personal data by design.</p>
      <Section h="What we collect"><p>Only what a lead sends us: their message and any contact details they include (name, email, phone, social handle). We extract business facts from the message (need, budget, timeline) and store them with the lead.</p></Section>
      <Section h="Test data"><p>All data in the demo and evaluation is synthetic. No real people's details are used.</p></Section>
      <Section h="How it is protected"><p>Contact details are masked in logs, audit records and the interface. Secrets such as API keys live in environment variables, never in the code. Webhooks are verified with an HMAC signature.</p></Section>
      <Section h="Language model providers"><p>Lead messages are sent to the model provider (OpenAI) to extract facts. Do not submit real personal data to the demo.</p></Section>
      <Section h="Opting out"><p>A lead can reply STOP at any time. Their contact is flagged and no automated message is sent afterwards.</p></Section>
      <Section h="Retention"><p>Records are kept for as long as the deployment runs. A production deployment would define a retention period and a deletion process.</p></Section>
    </Prose>
  );
}
