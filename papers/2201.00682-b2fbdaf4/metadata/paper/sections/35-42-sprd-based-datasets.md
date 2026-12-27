### **4.2 SPRD-based datasets** 

The Scholarly Paper Recommendation Dataset (abbreviation: SPRD)<sup>12</sup> was constructed by collecting publications written by 50 researchers of different seniority from the area of computer science which are contained in dblp from 2000 to 2006 [58,101,102]. The dataset contains 100,351 candidatepapersextractedfromtheACMDigitalLibraryaswellas citations and references for papers. Relevance assessments of papers relevant to their current interests of the 50 researchers are also included. 

A subset of SPRD, _SPRD_Senior_ , which contains only the data of senior researchers can also be constructed [99]. 

> 10 [https://dblp.uni-trier.de/xml/.](https://dblp.uni-trier.de/xml/) 

> 11 [https://www.aminer.org/citation.](https://www.aminer.org/citation) 

> 12 [(shortened) http://shorturl.at/cIQR1.](http://shorturl.at/cIQR1) 

123 

Scientific paper recommendation systems: a literature review of recent publications 

351 

**Table 5** Description of private datasets utilised in most recent related work with (unofficial) names. Datasets are grouped by their underlying data source if possible 

|Name|Used by|Description|
|---|---|---|
|DBLP + Citations v8 [105]|[63,64]|2,133_p_from 20_v_from 2000 to 2016, 39,530_a_, 15,708_p_topics|
|dblp + IEEE + ACM + Pubmed|[22]|Sources: dblp, IEEE, ACM, Pubmed. 3,394,616_p_(titles),_a_, publication<br>years, keywords,_r_|
|DBLP paths|[42]|1,782,700_p_(titles, abstracts, keywords), 2,052,414_a_, 18,936_v_, 100,000_t_,<br>9,590,600_i_|
|DBLP-Citation-network f. AMiner|[44]|63,469_p_from 2013 to 2019, 152,586_a_|
|dblp|[57]|2,126,267_p_, 8686_v_, 1,221,259_a_, 256,214_t_, 3765_u_relations|
|DBLP-REC|[96]|DBLP-Citation-network v11 + ScienceDirect + IEEE, 3,590,853_p_, 3,276,803<br>_a_, 35,254,530_c_|
|dblp + AMiner KG|[113]|KG with 223,431_a_, 337,561_p_, 5578_v_, 1179 keyword nodes, 16,328,642_c_|
|dblp + AMiner + venue|[116]|3,056,388_p_(titles, abstracts, keywords), 1,752,401_a_, 354,693 keywords,<br>11,397_v_,_c_, discipline labels|
|Citeulike_huge|[62]|210,137_p_, 3,039_u_, 284,960_u-p i_from Nov 2004 to Dec 2007|
|Citeulike_medium|[110]|2,065 users, 718 groups, 85,542_p_|
|Citeulike_tiny|[111]|1,659 users, 718 groups, 82,376_p_, 198,744_i_|
|ACM paths|[42]|2,385,057_p_(titles, abstracts, keywords), 2,004,398_a_, 269,467_v_, 61,618_t_,<br>12,048,682_i_|
|ACM citation network V8|[74–76]|1,669,237_p_(titles, abstracts),_v_,_a_|
|Scopus_tiny|[24,26]|2,000_p_|
|ScienceDirect + Scopus|[56]|_u_’s browsed_p_prior to first email from ScienceDirect,_p_metadata from<br>Scopus, 4,392 recommendation sessions (emails with clicks on_p_,_u_’<br>browsing history)|
|Scopus|[115]|528,224_p_,_a_,_r_, discipline tags|
|Scopus + venue|[116]|1,304,907_p_(titles, abstracts, keywords), 482,602_a_, 127,630 keywords, 7653<br>_v_,_c_, discipline labels|
|AMiner|[57]|2,070,699_p_, 263,250_v_, 1,557,147_a_, 735,059_t_, 9398_u_relations|
|AMiner + Wanfang|[29]|4 mio_p_. 3 sets: data from 2018 and 2019 (221,076_p_, 503,945_a_),<br>mathematical analysis (98,702_p_, 117,183_a_), image processing (49,098_p_,<br>107,290_a_)|
|AMiner_tiny|[30]|188 input_p_, 10 candidate_p_for each input|
|AMiner_huge|[108]|2,092,356_p_, 1,712,433_a_, 8,024,869_c_, 4,258,615 co-autorships|
|ACM C-D|[115]|43,380_p_from AMiner,_a_, ACM CSS tags|
|AAN_modified|[5,49]|21,455_p_from 312_v_from NLP, 17,342_a_, 113,367_c_|
|AAN_tiny|[106]|2082_p_(ids, titles, publication year), 8194_c_, avg. 7.87_c_per_p_,_a_,_v_|
|Sowiport|[28]|_u i_data from Mar 2017 to Oct 2018, 0.1% click-through rate|
|RARD_tiny|[30]|800 input_p_from Related-Article Recommendation Dataset from<br>Sowiport [13]|
|CiteSeer|[46]|1,100_p_, 10 sets of relevant_p_|
|CiteSeer_tiny|[94]|400_c_-pairs, 1,230_c_contexts|
|CiteSeer_medium|[92]|10_p_, 226_c_-pairs|
|Patents_tiny|[30]|67 input patents, 20 candidate patents for each input|
|Patents|[116]|182,260 patents, 73,974_a_|
|ACM H-I|[115]|70,090 patents with ownership from 2017,_r_, ACM CSS tags|
|Hep-TH graph|[61]|graph with 8,721_p_(keywords)|
|arXiv Hep-TH|[121]|∼29,000_p_, 350,000_c_, 14,909_a_, 428 journals|



123 

C. K. Kreutz, R. Schenkel 

352 

**Table 5** continued 

|Name|Used by|Description|
|---|---|---|
|MSA|[117]|101,205_p_, 190,146_c_in 300 conferences|
|MAG 2017|[121]|Based on data until 2017, area: intrusion detection in cyber security, 6428_p_,<br>94,887_c_, 18,890_a_, 6428 journals|
|MAG 2018|[45]|Based on MAG Azure database from Oct 2018, 206,676,892_p_|
|Physical Review A|[48]|393_p_from 2007 to 2009 with 2,664_c_from American Physical Society|
|ACL selection network|[107]|18,718_p_(titles, summaries) from ACL proceedings|
|prostate cancer|[1]|500_p_tagged with 5 categories|
|Peltarion|[19]|290_p_,_u i_from Dec 2018 to May 2021 of_u_of Peltarion Knowledge Center<br>who have read≥5_p_|
|Jabref|[28]|_u i_data from Mar 2017 to Oct 2018, 0.22% click-through rate|
|DM|[41]|8,301_p_from journals: DMKD, TKDE + conferences: KDD, ICDM, SDM|
|Graphs|[49]|Cora (1 graph, 2.7k nodes), TU-IMDB (1.5k graphs, 13 nodes each),<br>TU-MUTAG (188 molecules, 18 nodes)|
|SCHOLAT|[55]|34,518_p_(titles, abstracts, keywords),_a_|
|IEEE Xplore|[59]|3_p_(keywords),_r_,_a_appeared in IEEE between 2010 and 2017|
|KGs|[109]|Knowledge graphs, 600_p_from information retrieval + machine learning|
|Wanfang|[46]|500_p_, 5 sets of relevant_p_|
|Watson™for Genomics|[95]|15,320_p_from top 10 percentile genomics journals from Jun 2016|
|Wikipedia|[98]|1000_p_from Wikipedia, 20 topics|
|LibraryThing|[123]|120,150 books (titles, abstracts),_u_, 185,210 favourites records, 150,216<br>ratings, 139,530 reviews of 12,350_u_|



We used the following abbreviations: user(s) _u_ , paper(s) _p_ , interaction(s) _i_ , author(s) _a_ , venue(s) _v_ , reference(s) _r_ , citation(s) _c_ , term(s) _t_ 

These datasets specifically contain supervised labels provided by human annotators in the form of sets of papers, which researchers found relevant for themselves.
