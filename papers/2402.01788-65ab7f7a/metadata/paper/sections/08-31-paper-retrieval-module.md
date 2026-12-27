### **3.1 Paper Retrieval Module** 

In our toolkit, we retrieve relevant papers using the Semantic Scholar API (Kinney et al., 2023) and OpenAlex API (Priem et al., 2022). Other platforms could be used, but the S2 and OpenAlex platforms are well-adapted to this use case. Combined, they constitue a large-scale academic corpus comprising 300M+ metadata records across multiple research areas, providing information about papers’ metadata, authors, paper embedding, etc. The S2 Recommendations API also provides relevant papers similar to any seed paper. Figure 3 

> 4This paragraph was generated using our platform with some minor modifications based on a slightly different version of our abstract. 



<!-- Start of picture text -->
LLM based keyword<br>summarization<br>Abstract User provided<br>keywords<br>Seed paper for<br>recommendation<br><!-- End of picture text -->

Figure 3: Different retrieval strategies as discussed in Section 3.1 

shows our system’s different strategies. We describe these three settings that we use to search for references: 

- User provides an abstract or a research idea (roughly the length of the abstract). We prompt an LLM (see Figure 4) to summarize this abstract in keywords which can be used as a search query with most APIs. 

- Users can optionally also provide keywords that can improve search results. This is similar (in spirit) to how researchers search for related work with a search engine. This is particularly useful in interdisciplinary research, and authors would like to include the latest research from a particular domain, which could not be captured much in the abstract. 

- Lastly, any seed paper the user finds relevant enough to their idea could be used with the Recommendations API from search engines to provide other closely related papers.
