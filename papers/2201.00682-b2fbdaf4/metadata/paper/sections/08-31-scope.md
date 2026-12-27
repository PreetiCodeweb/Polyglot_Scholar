### **3.1 Scope** 

To the best of our knowledge the literature reviews by Bai et al. [9], Li and Zou [58] and Shahid et al. [92] are the most recent ones targeting the domain of scientific paper recommendation systems. They were accepted for publication or published in 2019 so they only consider paper recommendation systems up until 2019 at most. We want to bridge the gap between papers published after their surveys were finalised and current work so we only focus on the discussion of publications which appeared between January 2019 and October 2021 when this literature search was conducted. 

We conducted our literature search on the following digital libraries: ACM<sup>3</sup> , dblp<sup>4</sup> , GoogleScholar<sup>5</sup> and Springer<sup>6</sup> . Titles of considered publications had to contain either _paper_ , _article_ or _publication_ as well as some form of _recommend_ . 

> 2 Non-immediate variants allow using methods which require more time to compute recommendations. Temporal patterns of user behaviour couldbeincorporatedintherecommendationprocesstoidentifyafitting moment to present new recommendations to a user. The moment a recommendation is presented to a user influences their interest, as the delayed recommendation might no longer be relevant or does not fit the current task of a user. 

> 3 [https://dl.acm.org/.](https://dl.acm.org/) 

> 1 The most recent surveys [9,58,92] focusing on scientific paper recommendation appeared in 2019 such that this time frame is not yet covered. 

> 4 [https://dblp.uni-trier.de/.](https://dblp.uni-trier.de/) 

> 5 [https://scholar.google.com/.](https://scholar.google.com/) 

> 6 [https://link.springer.com/.](https://link.springer.com/) 

123 

Scientific paper recommendation systems: a literature review of recent publications 

337 



<!-- Start of picture text -->
Identification of studies via digital libraries and web sources<br>Records removed  before<br>Records identified from: screening :<br>ACM DL (n = 11) Records excluded that did<br>dblp (n = 43) not match query term<br>Google Scholar (n = 164) conditions, language and  Records identified from<br>Springer Link (n = 25) specified time frame references in any web source Records presented to the<br>Duplicates authors by external parties<br>Records’ title and abstract Records excluded:<br>screened and sought for retrieval Records removed of which<br>from any web source the full text was inaccessible<br>Records removed of which<br>the titles/abstract showed<br>they were out of scope<br>Records excluded:<br>No paper recommendation<br>Records’ full text assessed for  system but related work<br>eligibility (n = 14)<br>(n = 90) Records removed of which<br>the full text showed they were<br>out of scope<br>(n = 8)<br>References of records checked<br>(n = 68)<br>Methodology papers included in<br>review (n = 65)<br>Overview papers included in<br>review (n = 3)<br>n<br>o<br>it<br>a<br>c<br>ifit<br>n<br>e<br>dI<br>Screening<br>Included<br><!-- End of picture text -->

**Fig. 1** PRISMA workflow of our literature review process 

Papers had to be written in English to be observed. We judged relevance of retrieved publications by observing titles and abstracts if the title alone did not suffice to assess their topical relevance. In addition to these papers found by systematically searching digital libraries, we also considered their referenced publications if they were from the specified time period and of topical fit. For all papers their date of first publication determines their publication year which decides if they lie in our time observed time frame or not. For example, for journal articles we consider the point in time when they were first published online instead of the date on which they were published in an issue, for conference articles we consider the date of the conference instead a later date when they were published online. Figure 1 depicts the PRISMA [79] workflow for this study. 

We refrain from including works in our study which do not identify as scientific paper recommendation systems such as Wikipedia article recommendation [70,78,85] or general news article recommendation [33,43,103]. Citation recommendation systems [72,90,124] are also out of scope of this literature review. Even though citation and paper recommendation can be regarded as analogous [45], we argue the differing functions of citations [34] and tasks of these recommendation systems [67] should not be mixed with the problem of paper recommendation. Färber and Jatowt [32] also support this view by stating that both are disjunctive, 

with paper recommendation pursuing the goal of providing papers to read and investigate while incorporating user interaction data and citation recommendation supporting users with finding citations for given text passages.<sup>7</sup> We also consciously refrain from discussing the plethora of more area-independent recommender systems which could be adopted to the domain of scientific paper recommendation. 

Our literature research resulted in 82 relevant papers. Of these, three were review articles. We found 14 manuscripts which do not present paper recommendation systems but are relevant works for the area nonetheless, they are discussed in Sect. 3.6. This left 65 publications describing paper recommendation systems for us to analyse in the following.
