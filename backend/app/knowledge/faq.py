"""Approved answers the agent may give when a lead asks a question.

The model only PICKS an entry by id. The text below is what gets sent, so nothing is generated about
prices, timelines or commitments. Edit these to match the real business.
"""
FAQ: dict[str, tuple[str, str]] = {          # id -> (what the lead is asking, approved answer)
    "services": ("what services do you offer",
                 "We build websites and online stores, mobile apps, marketing and growth set-ups, and business automation."),
    "process": ("how does the consultation or the process work",
                "It starts with a free 30 minute video call on Google Meet where we understand your goals, then we send a written proposal."),
    "pricing": ("how much does it cost, what are your prices or rates",
                "Cost depends on scope, so we don't quote a number before understanding your project. We cover it on the consultation call."),
    "timeline": ("how long will it take, delivery time",
                 "Timelines depend on scope and are agreed on the consultation call."),
    "contact": ("how can I reach you, who will contact me",
                "A member of our team will follow up with you personally. You can also keep replying here."),
    "privacy": ("what do you do with my data",
                "We only use your details to respond to this enquiry, and you can reply STOP at any time to stop all messages."),
}
FALLBACK_NOTE = "If you'd like to book the call, just reply with one of the times above."
