#### **3.4.4 Embedding** 

We found a lot of approaches utilising some form of embedding based on existing document representation methods. We distinguish by embedding of papers, users and papers and sophisticated embedding from the proposed approaches. 

Among the most common methods was their application on _papers_ : in an unspecified representation [30, 119], Word2Vec [19,37,44,45,55,104,113], Word2Vec of LDA top words [24,107], Doc2vec [21,28,48,62,63,107], Doc2Vec of word pairs [109], BERT [123] and SBERT [5, 19]. Most times these approaches do not mention which part of the paper to use as input but some specifically mention the following parts: titles [37], titles and abstracts [28,45], titles, abstracts and bodies [48], keywords and paper [119]. 

Few approaches observed _user profiles and papers_ , here Word2Vec [21] and NPLM [29] embeddings were used. 

Several approaches embed the information in their own model embedding: a heterogeneous information network [5], a two-layer NN [37], a scientific social reference network [41], the TransE model [56], node embeddings [63], paper, author and venue embedding [116], user and item embedding [118], a GRU and association rule mining model [71], a GCN embedding of users [104] and an LSTM model [113].
