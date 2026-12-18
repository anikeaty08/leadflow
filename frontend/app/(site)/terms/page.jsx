import Prose, { Section } from "@/components/Prose";

export const metadata = { title: "Terms · Leadflow" };

export default function Terms() {
  return (
    <Prose eyebrow="Terms" title="Plain terms for a" accent="demo project.">
      <Section h="What this is"><p>Leadflow is a portfolio and assignment project that demonstrates automated lead handling. It is provided as is, without warranties, and is not a commercial service.</p></Section>
      <Section h="Acceptable use"><p>Use synthetic or test messages only. Do not send abusive content, real personal data, or attempt to disrupt the service.</p></Section>
      <Section h="Automated messages"><p>The system sends template messages to leads on connected channels and respects opt-out requests. Scores are advisory, and sensitive cases are reviewed by a person.</p></Section>
      <Section h="Changes"><p>These terms may change as the project evolves.</p></Section>
    </Prose>
  );
}
