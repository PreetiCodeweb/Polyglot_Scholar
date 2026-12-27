## **1 Introduction** 

Scientists have long used NLP systems like search engines to find and retrieve relevant papers. Scholarly engines, including Google Scholar, Microsoft Academic Graph, and Semantic Scholar, provide additional tools and structure to help researchers further. Following recent advances in large language models (LLMs), a new set of systems provides even more advanced features. For example, 

> *Equal contribution. 

Explainpaper<sup>1</sup> helps explain the contents of papers, and Writefull<sup>2</sup> helps with several writing tasks, including abstract and title generation. There are, of course, many other tasks where similar technologies could be helpful. 

Systems that help researchers with literature reviews hold promising prospects. The literature review is a difficult task that can be decomposed into several sub-tasks, including retrieving relevant papers and generating a related works section that contextualizes the proposed work compared to the existing literature. It is also a task where factual correctness is essential. In that sense, it is a challenging task for current LLMs, which are known to hallucinate. Overall, creating tools to help researchers more rapidly identify, summarize and contextualize relevant prior work could significantly help the research community. 

Recent works explore the task of literature review in parts or in full. For example, Lu et al. (2020) proposes generating the related works section of a paper using its abstract and a list of (relevant) references. Researchers also look at the whole task and build systems using LLMs like ChatGPT for literature review (Haman and Školník, 2023; Huang and Tan, 2023). While these LLMs tend to generate high-quality text, they are prone to hallucinations (Athaluri et al., 2023). For example, the Galactica system was developed to reason about scientific knowledge (Taylor et al., 2022). While it outperforms contemporary models on various scientific tasks, it generates made-up content like inaccurate citations and imaginary papers.<sup>3</sup> 

As a step forward, we explore retrievalaugmented-generation (RAG) to improve factual correctness (Lewis et al., 2020). The idea is to use the retrieval mechanism to obtain a relevant list of existing papers to be cited which provides relevant 

> [1https://www.explainpaper.com/](https://www.explainpaper.com/) 

> [2https://x.writefull.com/](https://x.writefull.com/) 

> [3see e.g., What Meta Learned from Galactica](https://venturebeat.com/ai/what-meta-learned-from-galactica-the-doomed-model-launched-two-weeks-before-chatgpt/) 



Figure 1: LitLLM Interface. Our system works on the Retrieval Augmented Generation (RAG) principle to generate the literature review grounded in retrieved relevant papers. User needs to provide the abstract in the textbox (in purple) and press send to get the generated related work (in red). First, the abstract is summarized into keywords (Section 3.1), which are used to query a search engine. Retrieved results are re-ranked (in blue) using the Paper Re-Ranking module (Section 3.2), which is then used as context to generate the related work (Section 3.3). Users could also provide a sentence plan (in green) according to their preference to generate a concise, readily usable literature review (See Section 3.3.2). 



<!-- Start of picture text -->
API<br>Relevant papers<br>Relevant papers<br>Relevant papers<br>Relevant papers<br>Query Search Engine Relevant papers<br>(Section 3.1)<br>Research idea/  Re-ranked papers<br>Re-ranked papersRe-ranked Re-ranking<br>Abstract<br>papers Module<br>(Section 3.2)<br>Generator<br>Plan<br>Module<br>(Section 3.3)<br>(Section 3.3.2)<br>Related work<br><!-- End of picture text -->

Figure 2: Schematic diagram of the modular pipeline used in our system. In the default setup, we summarize the research abstract into a keyword query, which is used to retrieve relevant papers from an academic search engine. We use an LLM-based reranker to select the most relevant paper relative to the provided abstract. Based on the re-ranked results and the user-provided summary of their work, we use an LLM-based generative model to generate the literature review, optionally controlled by a sentence plan. 

contextual knowledge for LLM based generation. 

LitLLM is an interactive tool to help scientists write the literature review or related work section of a scientific paper starting from a user-provided abstract (see Figure 1). The specific objectives of this work are to create a system to help users navigate through research papers and write a literature review for a given paper or project. Our main contributions are: 

- We provide a system based on a modular pipeline that conducts a literature review based on a user-proposed abstract. 

- We use Retrieval Augmented Generation (RAG) techniques to condition the generated related work on factual content and avoid hallucinations using multiple search techniques. 

- We incorporate sentence-based planning to promote controllable generation.
