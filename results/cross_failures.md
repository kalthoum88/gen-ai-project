# Cross-restaurant failures (real outputs of results/cross_raw.jsonl)

## C03 - rag (rep 1)
**Question:** Chkoun a9al se3r f livraison l Bouakal ?
**Failed checks:** ['price_equals:170', "missing_any_of:['fast pizza']"]
**Retrieved:** ['italian_corner:BBQ Special', 'italian_corner:Diavola', 'italian_corner:Hawaiian Special', 'italian_corner:general', 'pizza_house:general']
**Answer:** أقل سعر للتوصيل إلى بوعقال هو 180 دج، وذلك عند الطلب من مطعم Italian Corner.

## C03 - rag (rep 2)
**Question:** Chkoun a9al se3r f livraison l Bouakal ?
**Failed checks:** ['price_equals:170', "missing_any_of:['fast pizza']"]
**Retrieved:** ['italian_corner:BBQ Special', 'italian_corner:Diavola', 'italian_corner:Hawaiian Special', 'italian_corner:Mexican Hot', 'italian_corner:general']
**Answer:** أقل سعر للتوصيل إلى بوعقال هو 180 دينار جزائري.

## C03 - rag (rep 3)
**Question:** Chkoun a9al se3r f livraison l Bouakal ?
**Failed checks:** ['price_equals:170', "missing_any_of:['fast pizza']"]
**Retrieved:** ['italian_corner:BBQ Special', 'italian_corner:Diavola', 'italian_corner:Hawaiian Special', 'italian_corner:general', 'pizza_house:general']
**Answer:** أقل سعر للتوصيل إلى بوعقال هو 180 دج لدى مطعم Italian Corner.

## C05 - rag (rep 1)
**Question:** I want a pizza with anchovies. Which restaurants have one and what does it cost in Large?
**Failed checks:** ["missing_any_of:['italian corner']", 'missing_price:1100']
**Retrieved:** ['fast_pizza:Hawaiian Express', 'fast_pizza:Mini Margherita', 'fast_pizza:Napoli Express', 'fast_pizza:Seafood Mix', 'fast_pizza:general', 'pizza_house:Neapolitan']
**Answer:** Fast Pizza offers the Napoli Express with anchovies. A Large size costs 950 DA. 
Pizza House offers the Neapolitan with anchovies. A Large size costs 1000 DA.

## C05 - rag (rep 2)
**Question:** I want a pizza with anchovies. Which restaurants have one and what does it cost in Large?
**Failed checks:** ["missing_any_of:['italian corner']", 'missing_price:1100']
**Retrieved:** ['fast_pizza:Hawaiian Express', 'fast_pizza:Mini Margherita', 'fast_pizza:Napoli Express', 'fast_pizza:Seafood Mix', 'fast_pizza:general', 'pizza_house:Neapolitan']
**Answer:** Fast Pizza offers the Napoli Express with anchovies, which costs 950 DA for a Large. Pizza House offers the Neapolitan with anchovies, which costs 1000 DA for a Large.

## C05 - rag (rep 3)
**Question:** I want a pizza with anchovies. Which restaurants have one and what does it cost in Large?
**Failed checks:** ["missing_any_of:['italian corner']", 'missing_price:1100']
**Retrieved:** ['fast_pizza:Hawaiian Express', 'fast_pizza:Mini Margherita', 'fast_pizza:Napoli Express', 'fast_pizza:Seafood Mix', 'fast_pizza:general', 'pizza_house:Neapolitan']
**Answer:** Fast Pizza offers the Napoli Express with anchovies, which costs 950 DA in Large. Pizza House offers the Neapolitan with anchovies, which costs 1000 DA in Large.
