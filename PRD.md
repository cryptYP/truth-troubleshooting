## **VentureAgent — Refined PRD**

#### **HBSA × Anthropic Hackathon | Track: Economic Opportunity \+ Creative Flourishing**

---

### **1\. Vision & Reframe**

**Original vision:** Intelligent due diligence engine for VC firms.

**Reframed for this room:** VentureAgent democratizes access to rigorous venture evaluation — giving every founder, regardless of network or geography, a genuine shot at being heard. It multiplies a VC's surface area 10x so more founders get evaluated on merit, not connections.

**The hook:** 50,000+ startups are founded every year. The average seed VC takes \~50 meetings. That gap is not a talent gap — it's an access gap. VentureAgent closes it.

**Why Claude specifically:** Long-context reasoning across multi-modal inputs (PDFs, transcripts, GitHub), persistent memory across a deal's lifecycle, and multi-agent orchestration via the Claude Agent SDK — none of this is possible with a static LLM call.

---

### **2\. Target Users**

Primary: Analysts and Associates at Seed/Pre-Seed VC funds who do the initial screening work. Secondary: Partners who consume the final IC memos. Beneficiary (the human story): Founders who would otherwise never get a rigorous look.

---

### **3\. The Three Phases**

**Phase 1 — Cold Ingestion (The First Look)**

User inputs: pitch deck PDF, GitHub repo URL, founder LinkedIn URLs.

Agent swarm activates automatically:

* OSINT Agent crawls public founder history, maps relationships to a graph  
* Tech Audit Agent reads commit history, dependency tree, architecture signals  
* Market Agent benchmarks against comparable deals and flags regulatory risk

Output: A "First Look" brief with flagged risks and a generated list of probing questions for the first founder meeting. Delivered in under 60 seconds.

**Phase 2 — Continuous Deal Flow (The Differentiator)**

This is what no existing tool does. After the first meeting, the VC uploads raw notes or a transcript. The system doesn't just summarize — it cross-references every claim against the original deck.

Example: Deck says $10k MRR → transcript reveals this is projected, not realized → system flags the discrepancy automatically, updates the risk profile, and generates a sharper follow-up question set for round two.

The deal evolves as a living "Deal Graph" (KuzuDB) tracking relationships between founders, competitors, tech stacks, and market signals over time.

**Phase 3 — IC Preparation (The Deliverable)**

On demand, the system compiles everything into two structured outputs: a Bull Case memo and a Bear Case memo — ready for the investment committee. Includes sourced reasoning chains so partners can see exactly where every claim came from.

---

### **4\. Agent Architecture**

| Agent | Role |
| ----- | ----- |
| OSINT Agent | Founder background, network mapping, public signals |
| Tech Audit Agent | GitHub commit history, dependency vulnerabilities, architecture scalability |
| Market Agent | Comp analysis, TAM/SAM/SOM, regulatory flags |
| Transcript Agent | Ingests call notes → extracts claims → flags contradictions vs. deck |
| Devil's Advocate Agent | Sole job: tear down the thesis. Surfaces counter-signals proactively |
| IC Memo Agent | Synthesizes everything into Bull/Bear case presentation |

---

### **5\. Key Differentiators**

**Continuous deal state** — most VC tools are static. You input once, get a score. VentureAgent evolves alongside the investment process across every touchpoint.

**Contradiction detection** — the Transcript Agent cross-referencing claims over time is the wow demo moment. No competitor does this.

**"Show your work" traceability** — VCs will not trust a black box. Every output links back to the exact agent, reasoning chain, and source data. Click a $12M valuation comp and see exactly how it was derived.

**Devil's Advocate Agent** — combats confirmation bias, which is a known and costly problem in VC. This agent actively fights the thesis throughout the process.

**Graph-based deal memory** — KuzuDB captures relational signals that SQL can't (e.g. "this founder's former CTO is now at a direct competitor"). OSINT agents become dramatically more powerful with this structure.

---

### **6\. The Demo Plan (Hackathon Build Focus)**

Don't build all three phases. Win on Phase 2\.

**The moment:** Upload a pitch deck claiming $10k MRR. Then upload a founder interview transcript where the founder casually mentions the number is projected. Watch the Transcript Agent catch the contradiction in real time, update the risk profile, and generate a sharper follow-up question — automatically.

That's visceral, understandable to any judge, and technically non-trivial.

---

### **7\. Tech Stack**

* **Orchestration:** Claude Agent SDK (multi-agent, tool use, persistent memory)  
* **Graph DB:** KuzuDB (embedded, no server needed for hackathon)  
* **Web research:** Claude web search tool or Linkup API (your existing experience)  
* **PDF ingestion:** Claude document API  
* **Frontend:** Simple React dashboard — deal list, claim contradiction feed, memo export

---

### **8\. The Pitch Frame for Judges**

Open with Maya. A first-gen founder in Fresno with a genuinely great idea who will never get a warm intro to a Felicis partner. VentureAgent means her deck gets a real evaluation. Her claims get checked fairly. Her follow-up gets prepared properly. She gets a shot.

Then show the demo. Then close with: *"We're not replacing the VC. We're giving 10x more founders a seat at the table."*

