import { useState } from "react";
import { Header } from "./components/Header";
import { ChatConsultationView } from "./components/ChatConsultationView";
import { StatuteVerificationView } from "./components/StatuteVerificationView";

export function App() {
  const [activeTab, setActiveTab] = useState<"chat" | "verify">("chat");

  return (
    <div className="flex min-h-screen w-full flex-col bg-slate-950 text-slate-100 font-sans">
      <Header activeTab={activeTab} setActiveTab={setActiveTab} />
      <main className="flex-1 w-full flex flex-col">
        {activeTab === "chat" ? <ChatConsultationView /> : <StatuteVerificationView />}
      </main>
    </div>
  );
}

export default App;
