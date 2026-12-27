#### **3.4.12 Cosine similarity** 

Some form of cosine similarity was encountered in most (31) paper recommendation approaches. It is often applied between papers, between users, between users and papers and in other forms. 

For application _between papers_ we encountered the possibility of using unspecified embeddings: _unspecified word or vector representations_ of papers [30,48,107,110], papers’ key terms or top words [2,98] and key phrases [46]. We found some approaches using _vector space model_ variants: unspecified [59], tf vectors [39,88], tf-idf vectors [42,95,111], dimensionality reduced tf-idf vectors [86] and lastly, tf-idf and entity embeddings [56]. Some approaches incorporated more advanced embedding techniques: SBERT embeddings [5], Doc2Vec embeddings [28], Doc2Vec embeddings with incorporation of their emotional score [109] and NPLM representations [29]. 

Cosine similarity was used _between preferences or profiles of users and papers_ in the following ways: unspecified representations [63,84,113,115], Boolean representation of users and keywords [60], tf-idf vectors [21,74–76], cf-idf vectors [74–76] and hcf-idf vectors [74–76]. 

For _between users_ application of cosine similarity, we found unspecified representations [41] and time-decayed Word2Vec embeddings of users’ papers’ keyword [55]. 

_Other_ applications include the usage between input keywords and paper clusters [117] and between nodes in a graph represented by their neighbouring nodes [121,122].
