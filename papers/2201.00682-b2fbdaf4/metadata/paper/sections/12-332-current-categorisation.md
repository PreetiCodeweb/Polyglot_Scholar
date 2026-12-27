#### **3.3.2 Current categorisation** 

Recent paper recommendation systems can be categorised in 20 different dimensions by general information on the approach (G), already existing data directly taken from the papers used (D) and methods which might create or (re-)structure data, which are part of the approach (M): 

- (G) Personalisation (person.): The approach produces personalised recommendations. The recommended items depend on the person using the approach, if personalisation is not considered, the recommendation solely depends on the input keywords or paper. This dimension is related to the existence of user profiles. 

- (G) Input: The approach requires some form of input, either a paper (p), keywords (k), user (u) or something else, e.g. an advanced type of input (o). Hybrid forms are also possible. In some cases the input is not clearly specified throughout the paper so it is unknown (?). 

- (D) Title: The approach utilises titles of papers. 

- (D) Abstract (abs.): The approach utilises abstracts of papers. 

- (D) Keyword (key.): The approach utilises keywords of papers. These keywords are usually explicitly defined by the authors of papers, contrasting key phrases. 

- (D) Text: The approach utilises some type of text of papers which is not clearly specified as titles, abstracts or keywords. In the evaluation this approach might utilise specified text fragments of publications. 

- (D) Citation (cit.): The approach utilises citation information, e.g. numbers of citations or co-references. 

- (D) Historic interaction (inter.): The approach uses some sort of historic user-interaction data, e.g. previously authored, cited or liked publications. An approach can only include historic user-interaction data if it also somehow contains user profiles. 

- (M) User profile (user): The approach constructs some sort of user profile or utilises profile information. Most approaches using personalisation also construct user profiles but some do not explicitly construct profiles but rather encode user information in the used structures. 

123 

C. K. Kreutz, R. Schenkel 

340 

- (M) Popularity (popul.): The approach utilises some sort of popularity indication, e.g. CORE rank, numbers of citations<sup>9</sup> or number of likes. 

- (M) Key phrase (KP): The approach utilises key phrases. Key phrases are not explicitly provided by authors of papers but are usually computed from the titles and abstracts of papers to provide a descriptive summary, contrasting keywords of papers. 

- (M) Embedding (emb.): The approach utilises some sort of text or graph embedding technique, e.g. BERT or Doc2Vec. 

- (M) Topic model (TM): The approach utilises some sort of topic model, e.g. LDA. 

- (M) Knowledge graph (KG): The approach utilises or buildssomesortofknowledgegraph.Thisdimensionsurpasses the mere incorporation of a graph which describes a network of nodes and edges of different types. A knowledge graph is a sub-category of a graph. 

- (M) Graph: The approach actively builds or directly uses a graph structure, e.g. a knowledge graph or scientific heterogeneous network. Utilisation of a neural network is not considered in this dimension. 

- (M) Meta-path (path): The approach utilises meta-paths. They usually are composed from paths in a network. 

- (M) Random Walk (with Restart) (RW): The approach utilises Random Walk or Random Walk with Restart. 

- (M) Advanced machine learning (AML): The approach utilises some sort of advanced machine learning component in its core such as a neural network. Utilisation of established embedding methods which themselves use neural networks (e.g. BERT) are not considered in this dimension. We do not consider traditional and simple ML techniques such as k means in this dimension but rather mention methods explicitly defining a loss function, using multi-layer perceptrons or GCNs. 

- (M) Crawling (crawl.): The approach conducts some sort of web crawling step. 

- (M) Cosine similarity (cosine): The approach utilises cosine similarity at some point. 

Of the observed paper recommendation systems, six were general systems or methods which were only applied on the domain of paper recommendation [3,4,24,60,118,121]. Two were targeting explicit set-based recommendation of publications where only all papers in the set together satisfy users’ information needs [60,61], two recommend multiple papers [42,71] (e.g. on a path [42]), all the other approaches focused on recommendation of _k_ single papers. Only two approaches focus on recommendation of papers to user groups instead of single users [110,111]. Only one paper [56] 

> 9 The number of citations can be regarded both as an input data as well as a method to denote popularity. 

supports subscription-based recommendation of papers, all other approaches solely regarded a scenario in which papers were suggested straight away. 

Table 3 classifies the observed approaches according to the afore discussed dimensions.
