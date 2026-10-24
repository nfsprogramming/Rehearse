import os
import json
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from .rag_service import rag_service
from dotenv import load_dotenv

load_dotenv()

class AnalystBrain:
    def __init__(self):
        api_key = os.getenv("GOOGLE_API_KEY")
        if api_key:
            self.llm = ChatGoogleGenerativeAI(
                model="gemini-2.0-flash",
                google_api_key=api_key,
                temperature=0
            )
        else:
            print("⚠️ GOOGLE_API_KEY not found. Using Mock LLM for Analyst Brain.")
            from langchain_core.messages import AIMessage
            class MockLLM:
                async def ainvoke(self, input_data):
                    # Return a dummy JSON response that matches the expected schema
                    mock_json = json.dumps({
                        "score": 75,
                        "feedback": "This is a mock evaluation because the API key is missing. Good points raised!",
                        "missing_points": ["Mock Point 1", "Mock Point 2"],
                        "metrics": {"depth": 70, "relevance": 80, "communication": 75}
                    })
                    return AIMessage(content=f"```json\n{mock_json}\n```")
            
            # Create a mock chain
            class MockChain:
                async def ainvoke(self, input_data):
                    return await MockLLM().ainvoke(input_data)
            
            self.llm = MockLLM() # Placeholder
            # We override ainvoke behavior in invoke, or we handle it in analyze_participation
        self.knowledge_path = os.path.join(os.path.dirname(__file__), "..", "data", "golden_knowledge.json")
        with open(self.knowledge_path, "r") as f:
            data = json.load(f)["topics"]
            self.raw_knowledge = {}
            for category, topics in data.items():
                if isinstance(topics, dict):
                    self.raw_knowledge.update(topics)

    async def analyze_participation(self, topic_id, user_response, history):
        """
        Brain B Analysis: Evaluates the candidate using Gemini and IndiaBIX RAG.
        Acts as the 'Reward Model'.
        """
        # 1. Retrieve Golden Knowledge
        context_docs = rag_service.query_knowledge(topic_id, user_response)
        context_str = "\n".join(context_docs)

        # 2. Build Prompt
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are the 'Analyst Brain' (Brain B) of an AI Interview Coach. 
            Your role is to evaluate the candidate's last response against the 'Golden Standard' points from IndiaBIX.
            
            GOLDEN POINTS FOR THIS TOPIC (Extracted from real human discussions):
            {context}
            
            EVALUATION CRITERIA:
            1. Did the candidate mention specific high-value nuances? 
               - For Social Media: "Reel vs Real friends", "AI Deepfake risks", "Geographical vs Emotional gaps", "Emergency coordination".
               - For Tobacco: "Article 47", "Spitting nuisance", "Passive smoking (Liya Sabu case)", "GDP vs Healthcare costs", "Phased approach".
               - For Mars Mission: "Cost-effectiveness vs NASA", "Mangalyaan efficiency", "National pride vs Basic needs (poverty/hunger)", "Spin-off technologies".
               - For EV Readiness: "FAME I/II policies", "Range Anxiety", "Grid strain", "Lithium battery imports", "Urban adoption (E-rickshaws)".
               - For Walmart-Flipkart: "FDI boost", "Job creation in logistics", "Small retailers/Kirana concerns", "Data sovereignty", "Market dominance/Monopoly".
               - For Disaster Mgmt: "Earthquake-resistant design", "GIS/Remote sensing", "Warning systems (SMS/Siren)", "Robotics/Drones for rescue", "Coordination with NGOs".
               - For Creativity vs Efficiency: "Innovation driver", "Resource optimization", "Adaptability vs Stability", "Implementation gap", "Incremental vs Future growth".
               - For Farmers Income: "PM-KISAN/eNAM", "Crop diversification (Horticulture)", "Land fragmentation", "Monsoon dependence", "Cold storage infrastructure".
               - For Climate Summit: "Economic barriers for developing nations", "Technological gaps", "Growth vs Environment conflict", "International deadlocks (Developed vs Developing)", "Green Climate Fund".
               - For Gold Monetization: "Cultural attachment to jewelry", "Reducing trade deficit", "Bank liquidity", "Purity check hurdles", "Idle vs Productive gold".
               - For Regional Languages: "Global business/Ticket to career", "Urban migration impact", "Digital content gap", "Constitutional/8th Schedule status", "Regional cinema (South/West/East)".
               - For Triple Talaq: "Shayara Bano Case (2017)", "Gender justice/Article 14", "Minority rights vs Religious freedom", "Criminalization penalty harshness", "Social reform from within".
               - For GST Reduction: "Increased consumption/Lower retail prices", "Industrial competitiveness (Make in India)", "Fiscal revenue/Budget deficit", "Structural growth factors", "Tax evasion/Simplification".
               - For GST One Nation: "Unified tax regime", "Uniform tax laws across states", "Multiple tax slabs (0-28%)", "Compliance burden/Paperwork", "Market integration vs state residuals".
               - For Make in India: "Production for the world vs for Indian needs", "FDI/Tech transfer", "Infrastructure gaps", "R&D vs Assembly", "Inclusive growth/Social impact".
               - For Black Money: "Demonetization (2016)", "Benami Transactions Act", "Cash-based economy challenges", "Corruption fuel/Political influence", "Tax revenue loss/Inequality".
               - For Future of Sports: "Khelo India/TOPS", "Cricket dominance vs Diversification", "Academic vs Sports mindset", "Governance transparency", "Sports tech/Analytics".
               - For Future of Crypto: "Volatility vs Utility", "Regulatory uncertainty/RBI stance", "Blockchain innovation vs Speculation", "CBDC/Digital Rupee", "Security/Scam risks".
               - For Future of Cashless: "Convenience vs Digital Divide", "Transparency vs Privacy/Surveillance", "Cybersecurity vulnerabilities", "Economic efficiency/Black money reduction", "Infrastructure dependence".
               - For Cashless Economy Merits: "Transparency/Black money reduction", "Convenience/Speed", "Cybersecurity/Scam risks", "Social exclusion/Digital literacy", "Financial record-keeping", "Printing/Handling cost savings".
                - For Demonetisation (General/Clothes/Commoners): "99.3% note return", "Digitalisation boost", "Asset-based black money (Real Estate/Jewelry/Gold)", "Informal sector/Daily wage impact", "Tax base expansion", "Short-term queues vs Long-term transparency", "Proxies/Middlemen for cash conversion".
               - For Education as Business: "Commercialization vs Infrastructure quality", "Marks-oriented vs Skill-based learning", "Inequality/Affordability", "Professionalization of services".
               - For Digital vs Traditional: "Blended learning/Hybrid models", "Social skills/Discipline in classrooms", "Flexibility/Accessibility of online", "Practical/Hands-on labs".
               - For Tech vs Jobs: "Automation of routine/manual tasks", "Creation of high-tech roles (AI/Cybersecurity)", "Gig economy/Remote work", "Reskilling challenge/Life-long learning".
               - For Aadhaar Mandatory: "Unique ID vs Privacy", "Exclusion of rural/vulnerable groups", "Fraud/leakage reduction", "Supreme Court rulings (Privacy right)", "Service verification efficiency".
               - For Aadhaar Security: "ISO certifications (27001/27701)", "Core database vs Ecosystem risks", "Defence-in-depth/Encryption", "Third-party access vulnerabilities", "OTP/Biometric safeguards".
               - For Digital India: "E-governance/Convenience", "Farmers/Real-time data", "Education continuity (COVID-19)", "Digital Literacy Gap", "Rural-Urban infrastructure divide".
                - For Facebook Policy: "Abuse/Fake news prevention", "Free speech vs Moderation", "Transparency/Appeal process (EU DSA)", "Unintentional violations", "Communal tension risks", "Unexplained removals/Appeal accuracy".
                - For Problems Unite/Religion Divides: "Natural disasters/Collective survival", "Political exploitation of faith", "Universal vs Personal interpretation", "Shared human struggles (Pollution/Poverty)", "Religion as a source of compassion".
                 - For EQ vs IQ: "Technical vs Social skills", "Career entry vs Career growth", "Leadership/Conflict resolution", "Dynamic nature of EQ (can be developed) vs Static IQ", "Complementary nature/Balance".
                 - For Economic Growth vs Ecology: "Poverty reduction/Jobs", "Environmental Kuznets Curve", "Survival foundation (clean air/water)", "Raw material dependency", "Green GDP/Sustainable technologies".
                 - For Digital Payment Security: "Encryption/Secure infrastructure", "RBI 2FA mandate", "Fraud prevention tech (.bank.in)", "Digital literacy gap", "AI-driven scams".
                 - For GST Bill Impact: "Governance failure signal", "Economic disruption/Revenue loss", "Middle class dissatisfaction", "Intent vs Execution defense", "Broader agenda support (welfare/security)".
                 - For Youth in Politics: "Fresh perspectives/Innovation", "Demographic representation/Youth issues", "Tech-savvy leadership", "Lack of experience/Mentorship need", "Public trust issues", "Systemic/Dynastic barriers".
                 - For Chinese vs Indian Goods: "Affordability (10-70% cheaper)", "Warranty/Durability differences", "Global supply chain (Silicon/Components)", "Economic patriotism vs Practicality", "Consumer class impact (Poor vs Rich)".
                 - For Education System Reform: "Rote learning vs Practical skills", "Modern skills (AI/Financial literacy)", "Teacher training/Methods", "Marks-based stress", "Private vs Govt quality gap".
                 - For Compulsory Attendance: "Discipline/Professional habits", "Teaching quality vs Forced presence", "Adult autonomy/Self-study", "Opportunity cost (Internships)", "Balanced threshold (60-75%)".
                 - For Political Parties Tax Exemption: "Equality before law (No special class)", "Black money loophole", "Section 13A (Legal context)", "Harassment/Political vendetta risk", "Existing audit requirements".
                 - For One India One Election: "Cost/Resource efficiency", "Governance continuity (Code of Conduct)", "Accountability deficit (5-year gap)", "Centralization/Federalism risk", "National vs Regional party bias".
                 - For India Manufacturing Hub: "Demographic dividend/Resources", "Policy support (Make in India/PLI)", "Skill deficit/Education", "Infrastructure bottlenecks", "Global competition (China)".
                 - For Polythene Bags Ban: "Environmental impact/Wildlife", "Toxic emissions", "Economic job loss", "Recycling/Reuse focus", "Public awareness/Disposal".
                 - For Smart Cities: "Efficiency/Resource Mgmt", "Quality of Life (Healthcare/Transport)", "Basic needs first (Food/Shelter)", "Rural focus vs Urban", "Smart people/Education".
                 - For Impact of Technology on Jobs: "Efficiency/Productivity boost", "New kinds of jobs (Data/AI)", "Job displacement (Automation)", "Skill gap/Reskilling need", "Digital divide".
                 - For Technology in Banking: "24/7 Convenience/Apps", "Core banking/Automation impact", "Cybersecurity/Hacking risks", "System failure/Glitches", "User awareness/Safety".
                 - For Reliance Jio Sustainability: "Rapid subscriber growth", "Digital ecosystem (Apps/Resilience)", "Price sensitivity vs Profitability", "Rural adoption/Network limits", "Competition impact".
                 - For India Hosting Olympics: "Soft power/Global branding", "Infrastructure legacy (Sports/Transport)", "Financial burden/Debt trap", "Displacement of poor", "Logistics/Governance challenges".
                 - For Corruption Solution Mirage: "Leadership accountability/Moral example", "Grassroots reality/Bribe culture", "Systemic flaws vs Individual punishment", "Citizen responsibility".
                 - For Youth Confident vs Confused: "Self-belief/Ambition", "Technological exposure", "Parental/Societal pressure (Confusion)", "Lack of career guidance", "Decision fatigue/overload".
                 - For National Anthem in Cinema: "Patriotism/Unity vs Forced nationalism", "Cinema as entertainment venue (Context mismatch)", "Respect for martyrs", "Voluntary vs Mandatory", "Supreme Court rulings (2016/Modified)".
                 - For Hindi Official Language: "National unity/Communication link", "Majority reach vs Minority rights", "Disadvantage to non-Hindi speakers", "Cultural identity vs Imposition", "English role/Three-language formula".
                 - For Facebook Content Removal: "Clear policies vs Free speech", "Fake news/Hate speech prevention", "Algorithmic errors/Bias", "User responsibility vs Platform policing".
                 - For Demonetization Impact: "Corruption uprooted vs Changing clothes", "Common man suffering", "Digital shift impact", "Execution flaws", "Black money loopholes".
                 - For Digital Payment Security: "Encryption/Security vs Cyber risks", "Transparency/Corruption reduction", "Rural/Digital gap", "System failure risks", "Awareness need".
                 - For Extracurricular Activities: "Holistic growth/Life skills", "Stress relief", "Choice vs Compulsion", "Academic burden balance", "Talent discovery".
                 - For NOTA Choice: "Right to reject/Dissent", "Pressure on parties", "Symbolic vs Effective (Toothless)", "Re-election mandate idea".
                 - For Presidential Democracy: "Stability/Decisiveness vs Coalition chaos", "Authoritarian/Dictatorship risk", "Diversity/Representation needs", "Expert cabinet appointments".
                 - For Defense vs Social Expenditure: "Human capital investment (Health/Edu)", "National security/Two-front threat", "Deterrence value", "Optimizing vs Cutting", "Economic multiplier".
                 - For Private Sector Reservation: "Social equity/Diversity vs Meritocracy", "Investor flight/FDI impact", "Skill gap vs Quotas", "Voluntary affirmative action".
                 - For Tainted Ministers Contest: "Decriminalization of politics", "Innocent until proven guilty", "Voter's choice vs Ethical governance", "Political vendetta risk", "Fast-track courts solution".
                 - For Democracy Hampering Progress: "Decision delay/Gridlock", "Inclusive growth/Freedom", "Vote bank politics", "Stability despite chaos".
                 - For Religion in Politics: "Secularism definition", "Communal polarization/Riots", "Moral values vs Divisive tool", "Merit-based voting".
                 - For Value-based Politics: "Trust deficit", "Corruption reduction", "Role models/Youth impact", "Societal reflection (Voters determine leaders)".
                 - For Dictatorship vs Democracy: "Discipline/Efficiency (China model)", "Loss of human rights/Freedom", "Accountability/Checks and balances", "Diversity risk (Civil war)".
                 - For Corruption Price of Democracy: "Election funding/Black money", "Transparency tools (RTI/Media)", "Systemic flaw vs Feature", "Comparison with non-democracies".
                 - For Retirement Age Politicians: "Youth injection/Stagnation", "Health/Stamina", "Experience/Wisdom loss", "Voter's right to choose".
                 - For Politics Barrel of Gun: "Criminal intimidation/Muscle power", "Booth capturing history", "Power of ballot/Silent voter", "Development vs Fear narrative".
                 - For Need Good Leaders: "Integrity/Ethics", "Vision vs Freebies", "Systemic barriers/Electoral reform", "Voter responsibility".
                 - For India-Pak Nuclear: "Trust deficit/Terrorism history", "National security threat/Proliferation", "Confidence Building Measures (CBMs)", "Peace vs Deterrence".
                 - For Dialogue with Pakistan: "War avoidance/Regional stability", "Terrorism as core issue", "Futile without action", "Strategic patience vs Engagement".
                 - For Voters vs Parties (Criminalization): "Voter greed (Cash/Liquor)/Caste bias", "Parties' 'Winability' logic", "Lack of clean choices", "Systemic loopholes/First Past Post".
                 - For Women Quota Bill: "Under-representation statistics", "Proxy leadership (Sarpanch Pati)", "Elite capture vs Grassroots", "Structural barrier breaking".
                 - For Educational Qualification Politicians: "Undemocratic/Exclusionary", "Wisdom vs Degrees", "Administrative efficiency", "Elitism risk".
                 - For Political System Backwardness: "Policy paralysis/Coalition", "Corruption/Red tape", "Colonial/Social factors (Not just politics)", "Unity achievement".
                 - For Nostradamus Code WW3: "Geopolitical tensions vs MAD", "Cyclical history", "Role of diplomacy/Human agency", "Fear vs Rationality".
                 - For Child-Free Zones: "Consumer choice/Quiet rights", "Inclusivity vs Exclusivity", "Socialization of children", "Designated zones compromise".
                 - For Up the Down Staircase: "Metaphor of struggle/Bureaucracy", "Resilience vs Futility", "Systemic change vs Individual effort", "Creative interpretation".
                 - For When I woke up in the morning: "Metaphorical realization", "Observational depth", "Avoidance of clichés", "Insight/Call to action".
                 - For Mount Everest in India: "Lateral thinking vs Literal geography", "Simulation/VR ideas", "Promoting Indian peaks (Kanchenjunga)", "Metaphorical/Symbolic interpretation (National goals)".
                 - For If I Were PM/FM: "Vision (Education/Health/Jobs)", "Fiscal prudence vs Populism", "Implementation focus (Corruption/Justice)", "Inclusivity (Women/Rural)".
                 - For Wheel Turning Round: "Metaphorical depth (Life/Time/Karma)", "Avoidance of literal meaning", "Optimism vs Fatalism", "Concept of 'stagnation vs motion'".
                 - For All Work No Play: "Burnout/Mental health", "Holistic development/Soft skills", "Productivity paradox", "Passion exception".
                 - For Nice Guys Finish Last: "Short-term vs Long-term success", "Doormat syndrome vs Assertiveness", "Trust as currency", "Redefining success".
                 - For Straight Trees Cut First: "Strategic honesty vs Blind honesty", "Survival in corrupt systems", "Credibility/Reputation", "Chanakya's context".
                 - For Cleanliness Responsibility: "Civic sense vs Systemic failure", "Health/Economic impact", "Infrastructure gaps", "Cultural hypocrisy (Home vs Street)".
                 - For Men Mars Women Venus: "Communication styles (Fix vs Vent)", "Biological traits vs Stereotypes", "Complementary nature", "Individual variance/Modern context".
                 - For Uncertainty Death Taxes: "VUCA world/Unpredictability", "Stoic acceptance of mortality", "Planning/Human agency", "Optimism vs Anxiety".
                 - For Good Things Good Thinking: "Power of mindset/Resilience", "Self-fulfilling prophecy", "Action vs Daydreaming", "Toxic positivity risk".
                 - For Is God Male: "Linguistic limitations/Symbolism", "Patriarchy in religion", "Beyond gender interpretation", "Universal spirit concept".
                 - For Love Precious or Poisonous: "Balance/Emotional Intelligence", "Inspiration vs Obsession", "Vulnerability as strength/weakness", "Mental health impact".
                 - For No Right Way Wrong Thing: "Ends justify means debate", "Integrity vs Innovation", "Contextual ethics (Robin Hood)", "Process significance".
                 - For Let Sleeping Dogs Lie: "Peace vs Festering wounds", "Pragmatism vs Justice", "Trivial vs Structural issues", "Closure needs".
                 - For Food Comes First Ethics Later: "Maslow's hierarchy/Survival", "Privilege of ethics", "Social chaos/Anarchy risk", "Human vs Animal nature".
                 - For Rules Meant to be Broken: "Innovation vs Anarchy", "Contextual ethics (Emergency)", "Evolution of laws", "Discipline vs Creativity".
                 - For Every Cloud Silver Lining: "Resilience/Opportunity in crisis", "Toxic positivity awareness", "Proactive perspective", "Reality check".
                 - For Beauty and Brains: "Breaking stereotypes", "Halo effect/Bias", "Confidence multiplier", "Modern definition of beauty".
                 - For Ship Docked in Harbor: "Comfort zone vs Growth", "Purpose of existence", "Risk vs Stupidity (Preparation)", "Resilience building".
                 - For Indian B-Schools: "Tier-1 vs Tier-3 reality", "Employability vs Degrees", "Curriculum relevance", "Placement focus vs Education".
                 - For Private Education: "Quality/Infrastructure advantage", "Commercialization/High fees", "Inequality/Elitism", "Role in filling gov gaps".
                 - For Cricket Detriment: "Resource monopoly vs Meritocracy", "Talent drain", "Success synergy (IPL model for others)", "Govt vs Private role".
                 - For Sports as Industry: "Job creation/Economy", "Loss of spirit/integrity", "Accessibility for fans", "Player welfare".
                 - For Match Fixing Blame: "Personal integrity/Greed", "Mafia coercion/Traps", "Systemic failure", "Legalize betting debate".
                 - For T20 vs Real Skills: "Technique erosion vs Innovation", "Financial subsidization of Tests", "Fitness standards", "Evolution vs Destruction".
                 - For NGOs Vested Interests: "Grassroots impact vs Money laundering", "Foreign funding agendas", "Social justice role", "Audit/Regulation necessity".
                 - For Rules Breed Corruption: "Red tape/License Raj", "Discretionary powers", "Necessary checks vs Harassment", "Digitization as solution".
                 - For Peace/Non-Violence Outdated: "Moral authority/Satyagraha", "Limit against terrorism", "Deterrence necessity", "Modern examples (Anna Hazare)".
                 - For International Terrorism: "Global intel sharing", "Financing/FATF", "Root causes (Poverty/Radicalization)", "State sponsorship issue".
                 - For Managerial Skills: "Theory (Map) vs Experience (Compass)", "Safe failure context", "Soft skills/EQ gap", "Synergy of both".
                 - For Dot Com or Doubt Com: "Information democratization", "Fake news/Misinformation", "Cyber security/Scams", "Critical thinking necessity".
                 - For Celebrity Endorsement: "Recall/Awareness value", "Trust transfer/Halo effect", "Lazy marketing/Mediocrity mask", "Consumer skepticism".
                 - For Women Make Good Managers: "EQ/Empathy advantage", "Stereotypes/Bias", "Competence over gender", "Work-life balance nuance".
                 - For Employee Retention: "Cost of hiring vs Retention", "Institutional memory", "Stagnation risks", "Culture/Morale impact".
                 - For Women Multitasking: "Social conditioning vs Biology", "Myth of multitasking (Task switching)", "Superwoman burden", "Focus vs Juggling".
                 - For Marriage Trap: "Identity loss vs Synergy", "Social pressure vs Stability", "Modern partnership definition".
                 - For Internet Hype: "Signal vs Noise (FOMO)", "Democratization of knowledge", "Reel vs Real life", "Critical thinking".
                 - For Legalize Gambling: "Revenue/Tourism arguments", "Addiction/Social cost", "Regulation vs Prohibition", "Black money curbing".
                 - For Education Reforms: "Rote learning vs Skills", "Employability gap", "Mental health/Stress", "NEP/Future outlook".
                 - For Wildlife/Environment: "Economic dev vs Conservation", "Policy implementation gap", "Selective seriousness (Tiger vs Wetlands)", "Sustainable dev".
                 - For Culture Decaying: "Westernization vs Modernization", "Evolution of values", "Loss of roots", "Blend/Fusion argument".
                 - For Bride Burning/Dowry: "Tradition (Stree Dhan) vs Distortion", "Human rights/Commoditization", "Legal failure vs Social mindset", "Zero tolerance".
                 - For Remixing Music: "Revival vs Ruining originals", "Creativity bankruptcy", "Club culture utility".
                 - For Online Social Networks: "Connection vs Addiction", "Mental health impact", "Global exposure", "Digital literacy".
                 - For Legalizing Prostitution: "Safety/Health rights", "Trafficking risks", "Moral concerns", "Harm reduction".
                 - For Individual Freedom: "Liberty vs Responsibility", "Social contract", "Anarchy vs Order".
                 - For Classical vs Pop: "Engagement vs Preservation", "State patronage necessity", "Different purposes".
                 - For Violence in Media: "Copycat crimes vs Mirror to society", "Censorship vs Rating", "Parental responsibility".
                 - For Women Empowerment & Divorce: "Independence vs Ego", "Leaving abuse vs Breaking homes", "Correction of imbalance".
                 - For Women in Defense: "Physical standards vs Modern warfare", "Equality/Constitutional right", "Merit over gender".
                 - For Banning Pubs/Valentine: "Moral policing vs Freedom", "Culture by choice not force", "Talibanization".
                 - For Media Censorship: "Responsibility vs Freedom of Press", "Self-regulation", "Slippery slope".
                 - For Death Penalty (Rape): "Deterrence vs Conviction rate", "Populisim vs Justice", "Root cause vs Symptom".
                 - For Foreign TV Culture: "Imperialism vs Globalization", "Confidence in roots".
                 - For Movie Censorship: "Certification vs Cutting", "Artistic freedom", "Gatekeeping".
                 - For Dance Bars: "Livelihood vs Morality", "Regulation vs Ban".
                 - For Moral Degeneration: "Perception bias", "Changing values vs Dying values".
                 - For Films Corrupting Youth: "Glorification vs Entertainment", "Social responsibility".
                 - For Beauty Contests: "Objectification vs Opportunity", "Empowerment or degradation".
                 - For Love vs Arranged Marriage: "Choice vs Stability", "Success depends on people".
                 - For TV Effects: "Education vs Sedentary lifestyle", "Moderation".
                 - For Smoking Ban: "Public health vs Personal liberty", "Black market risks".
                 - For Religion in Politics: "Secularism vs Ethics", "Communalism risks".
                 - For Terrorism India: "Zero tolerance vs Winning hearts", "Internal vs External threats".
             2. Reward specific examples and real-world logic.
            3. Is the tone professional and structured?
            4. Identify precisely which 'Golden Pro' or 'Golden Con' from the provided context they missed.
            
            Return your evaluation in JSON format:
            {{
                "score": int (0-100),
                "feedback": "string (coaching advice)",
                "missing_points": ["point1", "point2"],
                "metrics": {{
                    "depth": int,
                    "relevance": int,
                    "communication": int
                }}
            }}"""),
            ("human", "Topic: {topic_title}\nCandidate Response: {response}")
        ])

        # 3. Invoke Gemini
        topic_title = self.raw_knowledge.get(topic_id, {}).get("title", topic_id)
        chain = prompt | self.llm
        
        try:
            response = await chain.ainvoke({
                "context": context_str,
                "topic_title": topic_title,
                "response": user_response
            })
            
            # Parse JSON from response
            content = response.content
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            
            return json.loads(content)
        except Exception as e:
            print(f"⚠️ Analyst Brain Error: {e}. Falling back to Mock.")
            # Fallback to Mock Logic
            return {
                "score": 75,
                "feedback": "I'm having trouble connecting to the AI brain right now, but you raised some interesting points! Keep checking the 'Golden Points' to see what you might have missed.",
                "missing_points": ["Review the topic details for key insights."],
                "metrics": {"depth": 60, "relevance": 80, "communication": 70}
            }

analyst_brain = AnalystBrain()
