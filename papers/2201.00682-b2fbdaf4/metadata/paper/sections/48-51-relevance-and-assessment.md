### **5.1 Relevance and assessment** 

Relevance of recommended publications can be evaluated against multiple target values: clicked papers [24,56, 104], references [44,115], references of recently authored papers [57], papers an author interacted with in the past [49], degree-of-relevancy which is determined by citation strength [94], a ranking based on future citation numbers [121] as well as papers accepted [26] or deemed relevant by authors [39,88]. 

Assessing the relevance of recommendations can also be conducted in different ways: the top n papers recommended by a system can be judged by either a referee team [109] or single persons [26,74,75]. Other options for relevance assessment are the usage of a dataset with user ratings [39,88] or emulation of users and their interests [1,57]. 

Table 6 holds information on utilised relevance indicators and target values which indicate relevance for the 54 discussed approaches. _Relevancy_ describes the method that defines which of the recommended papers are relevant: 

- Human rating: The approach is evaluated using assessments of real users of results specific to the approach. 

- Dataset: The approach is evaluated using some type of assessment of a target value which is not specific to the approach but from a dataset. The assessment was either conducted for another approach and re-used or it was collected independent of an approach. 

- Papers: The approach is evaluated by some type of assessment of a target value which is directly generated from the papers contained in the dataset such as citations or their keywords. 

The _target values_ in Table 6 describe the entities which the approach tried to approximate: 

– Clicked: The approximated target value is derived from users’ clicks on papers. 

- Read: The approximated target value is derived from users’ read papers. 

- Cited: The approximated target value is derived from cited papers. 

- Liked: The approximated target value is derived from users’ liked papers. 

- Relevancy: The approximated target value is derived from users’ relevance assessment of papers. 

- Otheruser:Theapproximatedtargetvalueisderivedfrom other entities associated with a user input, e.g. acceptance of users, users’ interest and relevancy of the recommended papers’ topics. 

- Other automatic: The approximated target value is automatically derived from other entities, e.g. user profiles, papers with identical references, degree-of-relevancy, keywords extracted from papers, papers containing the query keywords in the optimal Steiner tree, neighbouring (cited and referencing) papers, included keywords, the classification tag, future citation numbers and an unknown measure derived from a dataset. We refrain from trying to introduce sub-categories for this broad field. 

Onlythreeapproachesevaluateagainstmultipletargetvalues [21,30,104]. Six approaches (11.11%) utilise clicks of users, only one approach (1.85%) uses read papers as target value. Even though cited papers are not the main objective of paper recommendation systems but rather citation recommendation systems, this target was approximated by 13 (24.07%) of the observed systems. Ten approaches (18.52%) evaluated against liked papers, 15 (27.78%) against relevant papers and 13 (24.07%) against some other target value, either user input (three, 5.55%) or automatically derived (ten, 18.52%).
