## **1 Introduction** 

The rapidly increasing number of publications leads to a large quantity of possibly relevant papers [6] for more specific tasks such as finding related papers [28], finding ones to read [109] or literature search in general to inspire new directions and understand the state-of-the-art approaches [46]. Overall researchers typically spend a large amount of time on searching for relevant related work [7]. Keyword-based search options are insufficient to find relevant papers [9,52,109], they require some form of initial knowledge about a field. Oftentimes, users’ information needs are not explicitly specified [56] which impedes this task further. 

To close this gap, a plethora of paper recommendation systems have been proposed recently [37,39,88,104,117]. These systems should fulfil different functions: for junior researchers systems should recommend a broad variety of 

> B Christin Katharina Kreutz christin.kreutz@th-koeln.de Ralf Schenkel schenkel@uni-trier.de 

> 1 Cologne University of Applied Sciences, Cologne, Germany 

> 2 

> Trier University, Trier, Germany 

papers, for senior ones the recommendations should align more with their already established interests [9] or help them discover relevant interdisciplinary research [100]. In general paper recommendation approaches positively affect researchers’ professional lives as they enable finding relevant literature more easily and faster [50]. 

As there are many different approaches, their objectives and assumptions are also diverse. A simple problem definition of a paper recommendation system could be the following: given one paper recommend a list of papers fitting the source paper [68]. This definition would not fit all approaches as some specifically do not require any initial paper to be specified but instead observe a user as input [37]. Some systems recommend sets of publications fitting the queried terms only if these papers are all observed together [60,61], most of the approaches suggest a number of single publications as their result [37,39,88,117], such that any single one of these papers satisfies the information need of a user fully. Most approaches assume that all required data to run a system is present already [37,117] but some works [39,88] explicitly crawl general publication information or even abstracts and keywords from the web. 

In this literature review we observe papers recently publishedintheareaofscientificpaperrecommendationbetween 

123 

C. K. Kreutz, R. Schenkel 

336 

and including January 2019 and October 2021<sup>1</sup> . We strive to give comprehensive overviews on their utilised methods as well as their datasets, evaluation measures and open challenges of current approaches. Our contribution is fourfold: 

- We propose a current multidimensional characterisation of current paper recommendation approaches. 

- We compile a list of recently used datasets in evaluations of paper recommendation approaches. 

- We compile a list of recently used evaluation measures for paper recommendation. 

- We analyse existing open challenges and identify current novel problems in paper recommendation which could be specifically helpful for future approaches to address. 

In the following Sect. 2 we describe the general problem statement for paper recommendation systems before we dive into the literature review in Sect. 3. Section 4 gives insight into datasets used in current work. In the following Sect. 5 different definitions of relevance, relevance assessment as well as evaluation measures are analysed. Open challenges and objectives are discussed in detail in Sect. 7. Lastly Sect. 8 concludes this literature review.
