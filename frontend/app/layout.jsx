import "./globals.css";

export const metadata = {
  title: "Leadflow: lead automation",
  description: "Capture, qualify, score and route leads with LangGraph agents. Human handover built in.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <head>
        <link rel="preconnect" href="https://api.fontshare.com" crossOrigin="" />
        <link rel="stylesheet" href="https://api.fontshare.com/v2/css?f[]=satoshi@400,500,700,900&display=swap" />
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@1&display=swap" />
      </head>
      <body>
        {children}
      </body>
    </html>
  );
}
