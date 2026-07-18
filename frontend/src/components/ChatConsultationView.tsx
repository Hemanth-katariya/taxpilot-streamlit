import { useState } from "react";
import {
  Send,
  Bot,
  User,
  AlertTriangle,
  BookOpen,
  Calculator,
  HelpCircle,
  ChevronDown,
  ChevronUp,
  Tag,
  RefreshCw
} from "lucide-react";
import type { AskResponse } from "../types";
import { askQuestion } from "../services/api";

interface ChatMessage {
  id: string;
  sender: "user" | "bot";
  text: string;
  response?: AskResponse;
  isLoading?: boolean;
}

export const ChatConsultationView: React.FC = () => {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "init",
      sender: "bot",
      text: "Hello! I am **TaxPilot AI**, your agentic RAG assistant for Indian GST Acts, Rules, Notifications, and Circulars. Ask me any tax consultation question, calculate liabilities/late fees, or check composition eligibility."
    }
  ]);
  const [inputQuery, setInputQuery] = useState("");
  const [conversationId, setConversationId] = useState<string>("session-" + Math.random().toString(36).substring(2, 9));
  const [isSending, setIsSending] = useState(false);

  // Accordion toggle states per message
  const [expandedCards, setExpandedCards] = useState<Record<string, boolean>>({});

  const toggleAccordion = (id: string) => {
    setExpandedCards((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const handleSend = async (queryToSend?: string) => {
    const text = queryToSend || inputQuery;
    if (!text.trim() || isSending) return;

    const userMsgId = "user-" + Date.now();
    const botMsgId = "bot-" + Date.now();

    setMessages((prev) => [
      ...prev,
      { id: userMsgId, sender: "user", text },
      { id: botMsgId, sender: "bot", text: "", isLoading: true }
    ]);
    if (!queryToSend) setInputQuery("");
    setIsSending(true);

    try {
      const res = await askQuestion(text, conversationId);
      setMessages((prev) =>
        prev.map((msg) =>
          msg.id === botMsgId
            ? {
                ...msg,
                text: res.answer,
                response: res,
                isLoading: false
              }
            : msg
        )
      );
      if (res.conversation_id) setConversationId(res.conversation_id);
    } catch (err: any) {
      setMessages((prev) =>
        prev.map((msg) =>
          msg.id === botMsgId
            ? {
                ...msg,
                text: `Error processing query: ${err.message || "Unknown error occurred."}`,
                isLoading: false
              }
            : msg
        )
      );
    } finally {
      setIsSending(false);
    }
  };

  const resetSession = () => {
    const newId = "session-" + Math.random().toString(36).substring(2, 9);
    setConversationId(newId);
    setMessages([
      {
        id: "init-" + Date.now(),
        sender: "bot",
        text: "Started a fresh conversation session. All prior checkpointer memory facts cleared."
      }
    ]);
  };

  return (
    <div className="flex h-[calc(100vh-73px)] w-full flex-col bg-slate-950">
      {/* Session Header Bar */}
      <div className="flex items-center justify-between border-b border-slate-800/80 bg-slate-900/60 px-6 py-2.5 text-xs text-slate-400">
        <div className="flex items-center space-x-2">
          <Tag className="h-3.5 w-3.5 text-purple-400" />
          <span>Active Session ID:</span>
          <code className="rounded bg-slate-800 px-2 py-0.5 font-mono text-slate-300">{conversationId}</code>
        </div>
        <button
          onClick={resetSession}
          className="flex items-center space-x-1.5 rounded-lg border border-slate-700/80 bg-slate-800/50 px-3 py-1 text-slate-300 transition hover:bg-slate-800 hover:text-white"
        >
          <RefreshCw className="h-3 w-3" />
          <span>Reset Session Memory</span>
        </button>
      </div>

      {/* Messages Feed */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        <div className="mx-auto max-w-4xl space-y-6">
          {messages.map((msg) => (
            <div
              key={msg.id}
              className={`flex items-start space-x-4 ${msg.sender === "user" ? "flex-row-reverse space-x-reverse" : ""}`}
            >
              {/* Avatar */}
              <div
                className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl shadow-md ${
                  msg.sender === "user"
                    ? "bg-gradient-to-tr from-indigo-600 to-purple-600 text-white"
                    : "bg-slate-800 border border-slate-700 text-purple-400"
                }`}
              >
                {msg.sender === "user" ? <User className="h-5 w-5" /> : <Bot className="h-5 w-5" />}
              </div>

              {/* Message Bubble */}
              <div
                className={`flex flex-col space-y-3 rounded-2xl p-5 max-w-[85%] ${
                  msg.sender === "user"
                    ? "bg-purple-600/90 text-white shadow-lg shadow-purple-600/10 rounded-tr-none"
                    : "bg-slate-900/90 border border-slate-800/80 text-slate-200 shadow-xl rounded-tl-none"
                }`}
              >
                {msg.isLoading ? (
                  <div className="flex items-center space-x-2 py-2 text-slate-400">
                    <div className="h-4 w-4 animate-spin rounded-full border-2 border-purple-500 border-t-transparent"></div>
                    <span className="text-sm">Retrieving statutory citations and calculating tax liability...</span>
                  </div>
                ) : (
                  <>
                    {/* Domain Badge if Bot */}
                    {msg.response?.domain && (
                      <div className="flex items-center space-x-2 pb-1 border-b border-slate-800">
                        <span className="rounded bg-purple-500/15 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-purple-400 border border-purple-500/20">
                          {msg.response.domain} Domain
                        </span>
                        <span className="text-[11px] text-slate-400">
                          Confidence: {(msg.response.confidence_score * 100).toFixed(0)}%
                        </span>
                      </div>
                    )}

                    {/* Main Answer Text */}
                    <div className="text-sm leading-relaxed whitespace-pre-wrap font-normal">
                      {msg.text}
                    </div>

                    {/* Low Confidence Note */}
                    {msg.response?.low_confidence_explicit_note && (
                      <div className="flex items-center space-x-2 rounded-lg bg-amber-500/10 border border-amber-500/20 p-3 text-xs text-amber-300">
                        <AlertTriangle className="h-4 w-4 shrink-0 text-amber-400" />
                        <span>{msg.response.low_confidence_explicit_note}</span>
                      </div>
                    )}

                    {/* Inline Follow-up Question Prompt (Rule-based Fact Collector) */}
                    {msg.response?.is_followup_required && msg.response.followup_question && (
                      <div className="mt-3 rounded-xl border-2 border-purple-500/40 bg-purple-950/30 p-4 shadow-inner">
                        <div className="flex items-center space-x-2 text-purple-300 font-semibold text-xs mb-2">
                          <HelpCircle className="h-4 w-4 text-purple-400 animate-pulse" />
                          <span>REQUIRED STATUTORY FACTS MISSING</span>
                        </div>
                        <p className="text-xs text-slate-300 mb-3">{msg.response.followup_question}</p>
                        
                        <div className="flex items-center space-x-2">
                          <input
                            type="text"
                            placeholder="e.g. Turnover is 80 lakh and business is restaurant service..."
                            className="flex-1 rounded-lg border border-purple-500/30 bg-slate-900/90 px-3 py-1.5 text-xs text-white placeholder-slate-500 focus:border-purple-500 focus:outline-none"
                            onKeyDown={(e) => {
                              if (e.key === "Enter" && e.currentTarget.value) {
                                handleSend(e.currentTarget.value);
                              }
                            }}
                          />
                          <button
                            onClick={(e) => {
                              const input = e.currentTarget.previousElementSibling as HTMLInputElement;
                              if (input && input.value) handleSend(input.value);
                            }}
                            className="rounded-lg bg-purple-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-purple-500"
                          >
                            Answer
                          </button>
                        </div>
                      </div>
                    )}

                    {/* Compliance Risk Flags */}
                    {msg.response?.compliance_risk_flags && msg.response.compliance_risk_flags.length > 0 && (
                      <div className="mt-2 space-y-2">
                        {msg.response.compliance_risk_flags.map((flag, idx) => (
                          <div
                            key={idx}
                            className="flex items-start space-x-3 rounded-xl border border-rose-500/30 bg-rose-950/20 p-3 text-xs text-rose-200"
                          >
                            <AlertTriangle className="h-4 w-4 shrink-0 text-rose-400 mt-0.5" />
                            <div>
                              <div className="flex items-center space-x-2 font-semibold text-rose-300">
                                <span>{flag.title}</span>
                                <span className="rounded bg-rose-500/20 px-1.5 py-0.2 text-[9px] font-bold text-rose-400 border border-rose-500/30">
                                  {flag.severity} RISK
                                </span>
                              </div>
                              <p className="mt-1 text-rose-200/80 leading-normal">{flag.description}</p>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}

                    {/* Metadata Accordion Toggle (Citations & Calculation Tool) */}
                    {msg.response && (msg.response.citations.length > 0 || msg.response.calculation_details) && (
                      <div className="pt-2 border-t border-slate-800/80">
                        <button
                          onClick={() => toggleAccordion(msg.id)}
                          className="flex items-center justify-between w-full rounded-lg bg-slate-800/60 px-3 py-2 text-xs font-medium text-slate-300 hover:bg-slate-800 transition"
                        >
                          <div className="flex items-center space-x-3">
                            {msg.response.citations.length > 0 && (
                              <span className="flex items-center space-x-1 text-purple-400">
                                <BookOpen className="h-3.5 w-3.5" />
                                <span>{msg.response.citations.length} Verified Citations</span>
                              </span>
                            )}
                            {msg.response.calculation_details && (
                              <span className="flex items-center space-x-1 text-emerald-400">
                                <Calculator className="h-3.5 w-3.5" />
                                <span>Deterministic Calculation Breakdown</span>
                              </span>
                            )}
                          </div>
                          {expandedCards[msg.id] ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                        </button>

                        {/* Expanded Cards Content */}
                        {expandedCards[msg.id] && (
                          <div className="mt-3 space-y-3 pl-1">
                            {/* Calculation Details */}
                            {msg.response.calculation_details && (
                              <div className="rounded-xl border border-emerald-500/30 bg-emerald-950/15 p-3.5 text-xs text-slate-200 space-y-2">
                                <div className="flex items-center justify-between font-semibold text-emerald-400">
                                  <span className="flex items-center space-x-1.5">
                                    <Calculator className="h-4 w-4" />
                                    <span>Tool Executed: {msg.response.calculation_details.tool_name}</span>
                                  </span>
                                  <span className="text-[10px] bg-emerald-500/20 px-2 py-0.5 rounded border border-emerald-500/30">
                                    Zero Hallucination Guarantee
                                  </span>
                                </div>
                                <p className="text-slate-300 text-xs">{msg.response.calculation_details.explanation}</p>
                                <div className="rounded-lg bg-slate-900/90 p-2.5 font-mono text-emerald-300 text-[11px] border border-slate-800">
                                  {JSON.stringify(msg.response.calculation_details.outputs, null, 2)}
                                </div>
                              </div>
                            )}

                            {/* Citations List */}
                            {msg.response.citations.length > 0 && (
                              <div className="space-y-2">
                                <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                                  Statutory Provisions Referenced:
                                </div>
                                {msg.response.citations.map((cit, idx) => (
                                  <div
                                    key={idx}
                                    className="rounded-xl border border-slate-800 bg-slate-900/90 p-3 text-xs space-y-1.5 shadow-sm"
                                  >
                                    <div className="flex items-center justify-between">
                                      <div className="flex items-center space-x-2">
                                        <span className="font-bold text-white">{cit.section_number}</span>
                                        <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-purple-300 border border-slate-700">
                                          {cit.source_type}
                                        </span>
                                      </div>
                                      <span
                                        className={`rounded px-2 py-0.5 text-[10px] font-bold ${
                                          cit.status.toLowerCase() === "in_force"
                                            ? "bg-emerald-500/15 text-emerald-400 border border-emerald-500/30"
                                            : cit.status.toLowerCase() === "superseded"
                                            ? "bg-rose-500/15 text-rose-400 border border-rose-500/30"
                                            : "bg-amber-500/15 text-amber-400 border border-amber-500/30"
                                        }`}
                                      >
                                        {cit.status.toUpperCase()}
                                      </span>
                                    </div>
                                    {cit.title && <div className="font-medium text-slate-300">{cit.title}</div>}
                                    {cit.superseded_by && (
                                      <div className="text-[11px] text-amber-300 font-medium">
                                        ↳ Superseded by: {cit.superseded_by}
                                      </div>
                                    )}
                                  </div>
                                ))}
                              </div>
                            )}
                          </div>
                        )}
                      </div>
                    )}
                  </>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Input Bar */}
      <div className="border-t border-slate-800 bg-slate-900/90 p-4 backdrop-blur-md">
        <div className="mx-auto flex max-w-4xl items-center space-x-3">
          <input
            type="text"
            value={inputQuery}
            onChange={(e) => setInputQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") handleSend();
            }}
            placeholder="Ask anything about Indian GST law, Section 9 levy, composition eligibility, or late fee calculations..."
            disabled={isSending}
            className="flex-1 rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 text-sm text-white placeholder-slate-500 shadow-inner focus:border-purple-500 focus:outline-none focus:ring-1 focus:ring-purple-500 disabled:opacity-50"
          />
          <button
            onClick={() => handleSend()}
            disabled={isSending || !inputQuery.trim()}
            className="flex h-11 items-center justify-center rounded-xl bg-gradient-to-r from-purple-600 to-indigo-600 px-5 text-sm font-semibold text-white shadow-lg shadow-purple-600/30 transition hover:from-purple-500 hover:to-indigo-500 disabled:opacity-50 disabled:shadow-none"
          >
            <Send className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );
};
