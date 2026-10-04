# Retrieval diagnosis — hybrid, k=5, pool=30 chunks

buckets over 40 questions: {'miss': 8, 'buried': 8, 'partial': 12, 'ok': 12}

Legend in the script docstring. Fill in the verdict line, then count the verdicts.

## Q1 [thematic]  **PARTIAL**  — How should one act toward the results of one's actions?
- expected: ['BG2.47', 'BG2.48', 'BG2.49']   found in top 5: ['BG2.48', 'BG2.49']   first gold verse rank: 1
- word_overlap=1.00   gold_dist=0.355   top_dist=0.361   gap=-0.006   adjacent=['BG2.49~BG2.47', 'BG2.49~BG2.48', 'BG2.48~BG2.47', 'BG2.48~BG2.49']
- **gold says:**
  - `BG2.47` karmaṇyevādhikāraste mā phaleṣu kadācana . mā karmaphalaheturbhūrmā te saṅgo.astvakarmaṇi ||2-47|| || [raman] 2.47 As for obligatory, occasional and desiderative acts taught in the Vedas and associated with some result or other, you, an aspirant established in
  - `BG2.48` yogasthaḥ kuru karmāṇi saṅgaṃ tyaktvā dhanañjaya . siddhyasiddhyoḥ samo bhūtvā samatvaṃ yoga ucyate ||2-48|| || [raman] 2.48 Abandoning the attachment to kingdom, relatives etc., and established in Yoga, engage in war and such other activities. Perform these w
  - `BG2.49` dūreṇa hyavaraṃ karma buddhiyogāddhanañjaya . buddhau śaraṇamanviccha kṛpaṇāḥ phalahetavaḥ ||2-49|| || [raman] 2.49 All other kinds of action are far inferior to those done with evenness of mind, which consists in the renunciation of the main result and with e
- **retrieved top 5:**
  - ✔ `BG2.49` raman    (both) '2\n49\ndūreṇa hyavaraṃ karma buddhiyogāddhanañjaya .\nbuddhau śaraṇamanviccha kṛpaṇāḥ phalahetavaḥ ||2-49||\n2.49 All other kinds of action are far infer'
  -   `BG3.29` sankar   (both) '3\n29\nprakṛterguṇasammūḍhāḥ sajjante guṇakarmasu .\ntānakṛtsnavido mandānkṛtsnavinna vicālayet ||3-29||\n3.29 Those again, guna-sammudhah, who are wholl'
  -   `BG18.57` prabhu   (both) '18\n57\ncetasā sarvakarmāṇi mayi saṃnyasya matparaḥ .\nbuddhiyogamupāśritya maccittaḥ satataṃ bhava ||18-57||\nIn all activities just depend upon Me and'
  -   `BG3.26` prabhu   (both) '3\n26\nna buddhibhedaṃ janayedajñānāṃ karmasaṅginām .\njoṣayetsarvakarmāṇi vidvānyuktaḥ samācaran ||3-26||\nSo as not to disrupt the minds of ignorant me'
  - ✔ `BG2.48` sankar   (both) '2\n48\nyogasthaḥ kuru karmāṇi saṅgaṃ tyaktvā dhanañjaya .\nsiddhyasiddhyoḥ samo bhūtvā samatvaṃ yoga ucyate ||2-48||\n2.48 If action is not to be underta'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q4 [thematic]  **BURIED**  — Is the soul destroyed when the body dies?
- expected: ['BG2.20']   found in top 5: none   first gold verse rank: 7
- word_overlap=0.75   gold_dist=0.395   top_dist=0.371   gap=+0.025   adjacent=['BG2.17~BG2.20']
- **gold says:**
  - `BG2.20` na jāyate mriyate vā kadācin nāyaṃ bhūtvā bhavitā vā na bhūyaḥ . ajo nityaḥ śāśvato.ayaṃ purāṇo na hanyate hanyamāne śar || [raman] 2.20 As the self is eternal for the reasons mentioned (above), and hence free from modifications, it is said that all the attrib
- **retrieved top 5:**
  -   `BG18.21` prabhu   (both) '18\n21\npṛthaktvena tu yajjñānaṃ nānābhāvānpṛthagvidhān .\nvetti sarveṣu bhūteṣu tajjñānaṃ viddhi rājasam ||18-21||\nThat knowledge by which one sees tha'
  -   `BG13.32` prabhu   (both) '13\n32\nanāditvānnirguṇatvātparamātmāyamavyayaḥ .\nśarīrastho.api kaunteya na karoti na lipyate ||13-32||\nThose with the vision of eternity can see that'
  -   `BG2.17` prabhu   (both) '2\n17\navināśi tu tadviddhi yena sarvamidaṃ tatam .\nvināśamavyayasyāsya na kaścitkartumarhati ||2-17||\nThat which pervades the entire body you should k'
  -   `BG15.7` siva     (both) '15\n7\nmamaivāṃśo jīvaloke jīvabhūtaḥ sanātanaḥ .\nmanaḥṣaṣṭhānīndriyāṇi prakṛtisthāni karṣati ||15-7||\n15.7 An eternal portion of Myself having become'
  -   `BG13.28` prabhu   (both) '13\n28\nsamaṃ sarveṣu bhūteṣu tiṣṭhantaṃ parameśvaram .\nvinaśyatsvavinaśyantaṃ yaḥ paśyati sa paśyati ||13-28||\nOne who sees the Supersoul accompanying'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q13 [sanskrit-term]  **MISS**  — What does the Gita teach about the divine?
- expected: ['BG18.66']   found in top 5: none   first gold verse rank: None
- word_overlap=0.00   gold_dist=0.412   top_dist=0.337   gap=+0.074   adjacent=['BG18.68~BG18.66', 'BG18.69~BG18.66']
- **gold says:**
  - `BG18.66` sarvadharmānparityajya māmekaṃ śaraṇaṃ vraja . ahaṃ tvāṃ sarvapāpebhyo mokṣyayiṣyāmi mā śucaḥ ||18-66|| || [raman] 18.66 'Relinishing all Dharmas means the complete relinishment of the sense of agency, possessiveness, fruits etc., in the practising of Karma, J
- **retrieved top 5:**
  -   `BG18.68` siva     (both) '18\n68\nya idaṃ paramaṃ guhyaṃ madbhakteṣvabhidhāsyati .\nbhaktiṃ mayi parāṃ kṛtvā māmevaiṣyatyasaṃśayaḥ ||18-68||\n18.68 He who with supreme devotion to'
  -   `BG18.69` raman    (both) '18\n69\nna ca tasmānmanuṣyeṣu kaścinme priyakṛttamaḥ .\nbhavitā na ca me tasmādanyaḥ priyataro bhuvi ||18-69||\n18.69 There never exists nor has existed'
  -   `BG11.48` prabhu   (both) '11\n48\nna vedayajñādhyayanairna dānaira- na ca kriyābhirna tapobhirugraiḥ .\nevaṃrūpaḥ śakya ahaṃ nṛloke draṣṭuṃ tvadanyena kurupravīra ||11-48||\nO bes'
  -   `BG1.1` prabhu   (both) '1\n1\ndhṛtarāṣṭra uvāca .\ndharmakṣetre kurukṣetre samavetā yuyutsavaḥ .\nmāmakāḥ pāṇḍavāścaiva kimakurvata sañjaya ||1-1||\nDhṛtarāṣṭra said: O Sañjaya,'
  -   `BG15.20` sankar   (both) '15\n20\niti guhyatamaṃ śāstramidamuktaṃ mayānagha .\netadbuddhvā buddhimānsyātkṛtakṛtyaśca bhārata ||15-20||\n15.20 This guhyatamam, most secret, i.e. mo'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q14 [emotional-wellbeing]  **PARTIAL**  — How do I control my anger when I get upset?
- expected: ['BG2.62', 'BG2.63', 'BG16.21']   found in top 5: ['BG2.62', 'BG2.63']   first gold verse rank: 2
- word_overlap=0.67   gold_dist=0.468   top_dist=0.426   gap=+0.042   adjacent=['BG2.62~BG2.63', 'BG2.63~BG2.62', 'BG16.18~BG16.21']
- **gold says:**
  - `BG2.62` dhyāyato viṣayānpuṃsaḥ saṅgasteṣūpajāyate . saṅgātsañjāyate kāmaḥ kāmātkrodho.abhijāyate ||2-62|| || [raman] 2.62 Indeed, in respect of a person, whose attachment to sense-objects is expelled but whose mind is not focussed on Me, even though he controls the se
  - `BG2.63` krodhādbhavati sammohaḥ sammohātsmṛtivibhramaḥ . smṛtibhraṃśād buddhināśo buddhināśātpraṇaśyati ||2-63|| || [raman] 2.63 'From the loss of memory there comes the destruction of discrimination.' The meaning is that there will be destruction of the effect of eff
  - `BG16.21` trividhaṃ narakasyedaṃ dvāraṃ nāśanamātmanaḥ . kāmaḥ krodhastathā lobhastasmādetattrayaṃ tyajet ||16-21|| || [raman] 16.21 Those three which constitute the 'gateway of this hell' in the shape of demoniac nature, and are destructive of the self (Atman) - are kn
- **retrieved top 5:**
  -   `BG5.23` prabhu   (both) '5\n23\nśaknotīhaiva yaḥ soḍhuṃ prākśarīravimokṣaṇāt .\nkāmakrodhodbhavaṃ vegaṃ sa yuktaḥ sa sukhī naraḥ ||5-23||\nBefore giving up this present body, if'
  - ✔ `BG2.62` raman    (both) '2\n62\ndhyāyato viṣayānpuṃsaḥ saṅgasteṣūpajāyate .\nsaṅgātsañjāyate kāmaḥ kāmātkrodho.abhijāyate ||2-62||\n2.62 Indeed, in respect of a person, whose att'
  -   `BG5.23` raman    (both) '5\n23\nśaknotīhaiva yaḥ soḍhuṃ prākśarīravimokṣaṇāt .\nkāmakrodhodbhavaṃ vegaṃ sa yuktaḥ sa sukhī naraḥ ||5-23||\n5.23 When a man is able to withstand, i'
  -   `BG12.15` siva     (both) '12\n15\nyasmānnodvijate loko lokānnodvijate ca yaḥ .\nharṣāmarṣabhayodvegairmukto yaḥ sa ca me priyaḥ ||12-15||\n12.15 He by whom the world is not agitat'
  - ✔ `BG2.63` siva     (both) '2\n63\nkrodhādbhavati sammohaḥ sammohātsmṛtivibhramaḥ .\nsmṛtibhraṃśād buddhināśo buddhināśātpraṇaśyati ||2-63||\n2.63 From anger comes delusion; from de'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q15 [emotional-wellbeing]  **PARTIAL**  — How can I control lust and strong material desires?
- expected: ['BG3.37', 'BG3.39']   found in top 5: ['BG3.39']   first gold verse rank: 5
- word_overlap=0.40   gold_dist=0.383   top_dist=0.351   gap=+0.032   adjacent=['BG3.39~BG3.37']
- **gold says:**
  - `BG3.37` śrībhagavānuvāca . kāma eṣa krodha eṣa rajoguṇasamudbhavaḥ . mahāśano mahāpāpmā viddhyenamiha vairiṇam ||3-37|| || [raman] 3.37 The Lord said  The highly ravenous desire is born of the Guna Rajas originating from old subtle impressions. It has for its objects 
  - `BG3.39` āvṛtaṃ jñānametena jñānino nityavairiṇā . kāmarūpeṇa kaunteya duṣpūreṇānalena ca ||3-39|| || [raman] 3.39 The knowledge, having the self for its subject, of this embodied person (the Jiva) whose nature is knowledge, is enveloped by this constant enemy in the s
- **retrieved top 5:**
  -   `BG5.23` prabhu   (both) '5\n23\nśaknotīhaiva yaḥ soḍhuṃ prākśarīravimokṣaṇāt .\nkāmakrodhodbhavaṃ vegaṃ sa yuktaḥ sa sukhī naraḥ ||5-23||\nBefore giving up this present body, if'
  -   `BG3.43` prabhu   (both) '3\n43\nevaṃ buddheḥ paraṃ buddhvā saṃstabhyātmānamātmanā .\njahi śatruṃ mahābāho kāmarūpaṃ durāsadam ||3-43||\nThus knowing oneself to be transcendental'
  -   `BG2.62` prabhu   (both) '2\n62\ndhyāyato viṣayānpuṃsaḥ saṅgasteṣūpajāyate .\nsaṅgātsañjāyate kāmaḥ kāmātkrodho.abhijāyate ||2-62||\nWhile contemplating the objects of the senses,'
  -   `BG7.20` prabhu   (both) '7\n20\nkāmaistaistairhṛtajñānāḥ prapadyante.anyadevatāḥ .\ntaṃ taṃ niyamamāsthāya prakṛtyā niyatāḥ svayā ||7-20||\nThose whose intelligence has been stol'
  - ✔ `BG3.39` prabhu   (both) '3\n39\nāvṛtaṃ jñānametena jñānino nityavairiṇā .\nkāmarūpeṇa kaunteya duṣpūreṇānalena ca ||3-39||\nThus the wise living entity’s pure consciousness becom'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q16 [mind-and-discipline]  **PARTIAL**  — How do I stop my mind from wandering and stay focused?
- expected: ['BG6.34', 'BG6.35']   found in top 5: ['BG6.35']   first gold verse rank: 1
- word_overlap=0.40   gold_dist=0.446   top_dist=0.429   gap=+0.017   adjacent=['BG6.35~BG6.34']
- **gold says:**
  - `BG6.34` cañcalaṃ hi manaḥ kṛṣṇa pramāthi balavad dṛḍham . tasyāhaṃ nigrahaṃ manye vāyoriva suduṣkaram ||6-34|| || [raman] 6.34 For the mind, which is found to be fickle even in matters incessantly practised, cannot be firmly fixed by a person in one place. It agitates
  - `BG6.35` śrībhagavānuvāca . asaṃśayaṃ mahābāho mano durnigrahaṃ calam . abhyāsena tu kaunteya vairāgyeṇa ca gṛhyate ||6-35|| || [raman] 6.35 The Lord said  No doubt, the mind is hard to subdue on account of its fickle nature. However, it can be subdued with difficulty 
- **retrieved top 5:**
  - ✔ `BG6.35` siva     (both) '6\n35\nśrībhagavānuvāca .\nasaṃśayaṃ mahābāho mano durnigrahaṃ calam .\nabhyāsena tu kaunteya vairāgyeṇa ca gṛhyate ||6-35||\n6.35 The Blessed Lord said'
  -   `BG2.67` siva     (both) '2\n67\nindriyāṇāṃ hi caratāṃ yanmano.anuvidhīyate .\ntadasya harati prajñāṃ vāyurnāvamivāmbhasi ||2-67||\n2.67 For the mind, which follows in the wake of'
  -   `BG6.10` siva     (both) '6\n10\nyogī yuñjīta satatamātmānaṃ rahasi sthitaḥ .\nekākī yatacittātmā nirāśīraparigrahaḥ ||6-10||\n6.10 Let the Yogi try constantly to keep the mind st'
  -   `BG6.12` siva     (both) '6\n12\ntatraikāgraṃ manaḥ kṛtvā yatacittendriyakriyaḥ .\nupaviśyāsane yuñjyādyogamātmaviśuddhaye ||6-12||\n6.12 There, having made the mind one-pointed,'
  -   `BG6.13` siva     (both) '6\n13\nsamaṃ kāyaśirogrīvaṃ dhārayannacalaṃ sthiraḥ .\nsamprekṣya nāsikāgraṃ svaṃ diśaścānavalokayan ||6-13||\n6.13 Let him firmly hold his body, head an'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q17 [practical-life]  **PARTIAL**  — How should I eat well according to the Gita?
- expected: ['BG17.8', 'BG17.9', 'BG17.10', 'BG6.16']   found in top 5: ['BG6.16']   first gold verse rank: 1
- word_overlap=1.00   gold_dist=0.340   top_dist=0.340   gap=+0.000   adjacent=none
- **gold says:**
  - `BG17.8` āyuḥsattvabalārogyasukhaprītivivardhanāḥ . rasyāḥ snigdhāḥ sthirā hṛdyā āhārāḥ sāttvikapriyāḥ ||17-8|| || [raman] 17.8 To a man endowed with Sattva, foods preponderating in Sattva become dear. The foods preponderating in Sattva promote longevity. Again they pr
  - `BG17.9` kaṭvamlalavaṇātyuṣṇatīkṣṇarūkṣavidāhinaḥ . āhārā rājasasyeṣṭā duḥkhaśokāmayapradāḥ ||17-9|| || [raman] 17.9 The foods that are bitter, sour, very salty, over-hot, very pungent, dry and burning, are those that they the taste (Rasa) of bitterness and sourness, t
  - `BG17.10` yātayāmaṃ gatarasaṃ pūti paryuṣitaṃ ca yat . ucchiṣṭamapi cāmedhyaṃ bhojanaṃ tāmasapriyam ||17-10|| || [raman] 17.10 Stale (Yatayamam) means that food which has lost its original state, being kept for a long time. Tasteless (Gatarasam) means that which has los
  - `BG6.16` nātyaśnatastu yogo.asti na caikāntamanaśnataḥ . na cātisvapnaśīlasya jāgrato naiva cārjuna ||6-16|| || [raman] 6.16 Over-eating and excessive fasting are opposed to Yoga. So also are excessive recreation and non-recreation, too much of sleep and too much of vi
- **retrieved top 5:**
  - ✔ `BG6.16` prabhu   (both) '6\n16\nnātyaśnatastu yogo.asti na caikāntamanaśnataḥ .\nna cātisvapnaśīlasya jāgrato naiva cārjuna ||6-16||\nThere is no possibility of one’s becoming a'
  -   `BG9.27` prabhu   (both) '9\n27\nyatkaroṣi yadaśnāsi yajjuhoṣi dadāsi yat .\nyattapasyasi kaunteya tatkuruṣva madarpaṇam ||9-27||\nWhatever you do, whatever you eat, whatever you'
  - ✔ `BG6.16` sankar   (both) '6\n16\nnātyaśnatastu yogo.asti na caikāntamanaśnataḥ .\nna cātisvapnaśīlasya jāgrato naiva cārjuna ||6-16||\n6.16 (Tu, but) O Arjuna, Yoga na asti, is no'
  -   `BG18.57` prabhu   (both) '18\n57\ncetasā sarvakarmāṇi mayi saṃnyasya matparaḥ .\nbuddhiyogamupāśritya maccittaḥ satataṃ bhava ||18-57||\nIn all activities just depend upon Me and'
  -   `BG18.63` prabhu   (both) '18\n63\niti te jñānamākhyātaṃ guhyādguhyataraṃ mayā .\nvimṛśyaitadaśeṣeṇa yathecchasi tathā kuru ||18-63||\nThus I have explained to you knowledge still'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q18 [practical-life]  **PARTIAL**  — How can I balance my work, daily duties, and spiritual life?
- expected: ['BG2.47', 'BG3.19', 'BG6.17']   found in top 5: ['BG2.47']   first gold verse rank: 5
- word_overlap=0.67   gold_dist=0.416   top_dist=0.411   gap=+0.006   adjacent=none
- **gold says:**
  - `BG2.47` karmaṇyevādhikāraste mā phaleṣu kadācana . mā karmaphalaheturbhūrmā te saṅgo.astvakarmaṇi ||2-47|| || [raman] 2.47 As for obligatory, occasional and desiderative acts taught in the Vedas and associated with some result or other, you, an aspirant established in
  - `BG3.19` tasmādasaktaḥ satataṃ kāryaṃ karma samācara . asakto hyācarankarma paramāpnoti pūruṣaḥ ||3-19|| || [raman] 3.19 Therefore, considering that work has to be performed with detachment, you perform it, considering yourself a non-agent. This will be declared in the
  - `BG6.17` yuktāhāravihārasya yuktaceṣṭasya karmasu . yuktasvapnāvabodhasya yogo bhavati duḥkhahā ||6-17|| || [raman] 6.17 The 'yoga which destroys all sorrows,' i.e., unties bondages, is successfully practised by him who is temperate in eating and recreation, temperate 
- **retrieved top 5:**
  -   `BG3.8` prabhu   (both) '3\n8\nniyataṃ kuru karma tvaṃ karma jyāyo hyakarmaṇaḥ .\nśarīrayātrāpi ca te na prasiddhyedakarmaṇaḥ ||3-8||\nPerform your prescribed duty, for doing so'
  -   `BG3.23` prabhu   (both) '3\n23\nyadi hyahaṃ na varteyaṃ jātu karmaṇyatandritaḥ .\nmama vartmānuvartante manuṣyāḥ pārtha sarvaśaḥ ||3-23||\nFor if I ever failed to engage in caref'
  -   `BG3.26` prabhu   (both) '3\n26\nna buddhibhedaṃ janayedajñānāṃ karmasaṅginām .\njoṣayetsarvakarmāṇi vidvānyuktaḥ samācaran ||3-26||\nSo as not to disrupt the minds of ignorant me'
  -   `BG12.10` prabhu   (both) '12\n10\nabhyāse.apyasamartho.asi matkarmaparamo bhava .\nmadarthamapi karmāṇi kurvansiddhimavāpsyasi ||12-10||\nIf you cannot practice the regulations of'
  - ✔ `BG2.47` prabhu   (both) '2\n47\nkarmaṇyevādhikāraste mā phaleṣu kadācana .\nmā karmaphalaheturbhūrmā te saṅgo.astvakarmaṇi ||2-47||\nYou have a right to perform your prescribed d'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q19 [emotional-wellbeing]  **PARTIAL**  — How to deal with grief and sadness when a loved one dies?
- expected: ['BG2.11', 'BG2.13', 'BG2.20', 'BG2.22']   found in top 5: ['BG2.11', 'BG2.13']   first gold verse rank: 2
- word_overlap=0.40   gold_dist=0.431   top_dist=0.408   gap=+0.024   adjacent=['BG2.13~BG2.11', 'BG2.15~BG2.13', 'BG2.11~BG2.13']
- **gold says:**
  - `BG2.11` śrībhagavānuvāca . aśocyānanvaśocastvaṃ prajñāvādāṃśca bhāṣase . gatāsūnagatāsūṃśca nānuśocanti paṇḍitāḥ ||2-11|| || [raman] 2.11 The Lord said  You are grieving for those who do not deserve to be grieved for. You also speak words of wisdom about the nature of
  - `BG2.13` dehino.asminyathā dehe kaumāraṃ yauvanaṃ jarā . tathā dehāntaraprāptirdhīrastatra na muhyati ||2-13|| || [raman] 2.13 As the self is eternal, one does not grieve, thinking that the self is lost, when an embodied self living in a body gives up the state of chil
  - `BG2.20` na jāyate mriyate vā kadācin nāyaṃ bhūtvā bhavitā vā na bhūyaḥ . ajo nityaḥ śāśvato.ayaṃ purāṇo na hanyate hanyamāne śar || [raman] 2.20 As the self is eternal for the reasons mentioned (above), and hence free from modifications, it is said that all the attrib
  - `BG2.22` vāsāṃsi jīrṇāni yathā vihāya navāni gṛhṇāti naro.aparāṇi . tathā śarīrāṇi vihāya jīrṇāni anyāni saṃyāti navāni dehī ||2- || [raman] 2.22 That those who give up their bodies in a righteous war get more beauteous bodies than before, is known through the scriptur
- **retrieved top 5:**
  -   `BG2.26` raman    (both) '2\n26\natha cainaṃ nityajātaṃ nityaṃ vā manyase mṛtam .\ntathāpi tvaṃ mahābāho naivaṃ śocitumarhasi ||2-26||\n2.26 Besides, if you consider this self as'
  - ✔ `BG2.13` raman    (both) '2\n13\ndehino.asminyathā dehe kaumāraṃ yauvanaṃ jarā .\ntathā dehāntaraprāptirdhīrastatra na muhyati ||2-13||\n2.13 As the self is eternal, one does not'
  -   `BG2.15` raman    (both) '2\n15\nyaṃ hi na vyathayantyete puruṣaṃ puruṣarṣabha .\nsamaduḥkhasukhaṃ dhīraṃ so.amṛtatvāya kalpate ||2-15||\n2.15 That person endowed with courage, wh'
  - ✔ `BG2.11` siva     (both) '2\n11\nśrībhagavānuvāca .\naśocyānanvaśocastvaṃ prajñāvādāṃśca bhāṣase .\ngatāsūnagatāsūṃśca nānuśocanti paṇḍitāḥ ||2-11||\n2.11 The Blessed Lord said  Th'
  -   `BG2.28` raman    (both) '2\n28\navyaktādīni bhūtāni vyaktamadhyāni bhārata .\navyaktanidhanānyeva tatra kā paridevanā ||2-28||\n2.28 Human beings etc., (i.e., bodies) exist as en'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q20 [emotional-wellbeing]  **PARTIAL**  — How do I overcome stress, anxiety, and fear of the future?
- expected: ['BG2.56', 'BG12.15']   found in top 5: ['BG12.15']   first gold verse rank: 1
- word_overlap=0.60   gold_dist=0.526   top_dist=0.486   gap=+0.040   adjacent=none
- **gold says:**
  - `BG2.56` duḥkheṣvanudvignamanāḥ sukheṣu vigataspṛhaḥ . vītarāgabhayakrodhaḥ sthitadhīrmunirucyate ||2-56|| || [raman] 2.56 Even when there are reasons for grief like separation from beloved ones, his mind is not perturbed, i.e., he is not aggrieved. He has no longing t
  - `BG12.15` yasmānnodvijate loko lokānnodvijate ca yaḥ . harṣāmarṣabhayodvegairmukto yaḥ sa ca me priyaḥ ||12-15|| || [raman] 12.15 That person who is engaged in Karma Yoga does not become the cause of 'fear to the world'; he does nothing to cause fear to the world. He ha
- **retrieved top 5:**
  - ✔ `BG12.15` prabhu   (both) '12\n15\nyasmānnodvijate loko lokānnodvijate ca yaḥ .\nharṣāmarṣabhayodvegairmukto yaḥ sa ca me priyaḥ ||12-15||\nHe by whom no one is put into difficulty'
  -   `BG16.12` abhinav  (both) '16\n12\nāśāpāśaśatairbaddhāḥ kāmakrodhaparāyaṇāḥ .\nīhante kāmabhogārthamanyāyenārthasañcayān ||16-12||\n16.9-12 Etam etc. upto arthasancayam :  Their an'
  - ✔ `BG12.15` siva     (both) '12\n15\nyasmānnodvijate loko lokānnodvijate ca yaḥ .\nharṣāmarṣabhayodvegairmukto yaḥ sa ca me priyaḥ ||12-15||\n12.15 He by whom the world is not agitat'
  -   `BG1.29` prabhu   (both) '1\n29\nsīdanti mama gātrāṇi mukhaṃ ca pariśuṣyati .\nvepathuśca śarīre me romaharṣaśca jāyate ||1-29||\nMy whole body is trembling, my hair is standing o'
  -   `BG5.27` prabhu   (both) '5\n27\nsparśānkṛtvā bahirbāhyāṃścakṣuścaivāntare bhruvoḥ .\nprāṇāpānau samau kṛtvā nāsābhyantaracāriṇau ||5-27||\nShutting out all external sense objects'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q21 [mind-and-discipline]  **BURIED**  — What should I do when I feel lazy, dull, or unmotivated?
- expected: ['BG14.8', 'BG18.39']   found in top 5: none   first gold verse rank: 8
- word_overlap=0.50   gold_dist=0.458   top_dist=0.472   gap=-0.014   adjacent=none
- **gold says:**
  - `BG14.8` tamastvajñānajaṃ viddhi mohanaṃ sarvadehinām . pramādālasyanidrābhistannibadhnāti bhārata ||14-8|| || [raman] 14.8 By 'false knowledge' is here to be understood as what is other than knowledge. What is called knowledge is right perception of things. What is ot
  - `BG18.39` yadagre cānubandhe ca sukhaṃ mohanamātmanaḥ . nidrālasyapramādotthaṃ tattāmasamudāhṛtam ||18-39|| || [raman] 18.39 Pleasure of the Tamasika type causes delusion to the self at the beginning and the end of enjoyment. Here 'delusion' means the absence of knowled
- **retrieved top 5:**
  -   `BG18.28` prabhu   (both) '18\n28\nayuktaḥ prākṛtaḥ stabdhaḥ śaṭho naiṣkṛtiko.alasaḥ .\nviṣādī dīrghasūtrī ca kartā tāmasa ucyate ||18-28||\nThe worker who is always engaged in wor'
  -   `BG3.29` sankar   (both) '3\n29\nprakṛterguṇasammūḍhāḥ sajjante guṇakarmasu .\ntānakṛtsnavido mandānkṛtsnavinna vicālayet ||3-29||\n3.29 Those again, guna-sammudhah, who are wholl'
  -   `BG3.26` siva     (both) '3\n26\nna buddhibhedaṃ janayedajñānāṃ karmasaṅginām .\njoṣayetsarvakarmāṇi vidvānyuktaḥ samācaran ||3-26||\n3.26 Let no wise man unsettle the mind of ign'
  -   `BG18.28` siva     (both) '18\n28\nayuktaḥ prākṛtaḥ stabdhaḥ śaṭho naiṣkṛtiko.alasaḥ .\nviṣādī dīrghasūtrī ca kartā tāmasa ucyate ||18-28||\n18.28 Unsteady, vulgar, unbending, chea'
  -   `BG3.26` sankar   (both) '3\n26\nna buddhibhedaṃ janayedajñānāṃ karmasaṅginām .\njoṣayetsarvakarmāṇi vidvānyuktaḥ samācaran ||3-26||\n3.26 Vidvan the enlightened man; na janayet,'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q22 [duty-and-work]  **PARTIAL**  — How to make hard decisions without fear of failure?
- expected: ['BG2.47', 'BG2.48', 'BG2.38']   found in top 5: ['BG2.48']   first gold verse rank: 4
- word_overlap=0.50   gold_dist=0.481   top_dist=0.480   gap=+0.001   adjacent=['BG2.48~BG2.47']
- **gold says:**
  - `BG2.47` karmaṇyevādhikāraste mā phaleṣu kadācana . mā karmaphalaheturbhūrmā te saṅgo.astvakarmaṇi ||2-47|| || [raman] 2.47 As for obligatory, occasional and desiderative acts taught in the Vedas and associated with some result or other, you, an aspirant established in
  - `BG2.48` yogasthaḥ kuru karmāṇi saṅgaṃ tyaktvā dhanañjaya . siddhyasiddhyoḥ samo bhūtvā samatvaṃ yoga ucyate ||2-48|| || [raman] 2.48 Abandoning the attachment to kingdom, relatives etc., and established in Yoga, engage in war and such other activities. Perform these w
  - `BG2.38` sukhaduḥkhe same kṛtvā lābhālābhau jayājayau . tato yuddhāya yujyasva naivaṃ pāpamavāpsyasi ||2-38|| || [raman] 2.38 Thus, knowing the self to be eternal, different from the body and untouched by all corporeal alities, remaining unaffected by pleasure and pain
- **retrieved top 5:**
  -   `BG18.26` prabhu   (both) '18\n26\nmuktasaṅgo.anahaṃvādī dhṛtyutsāhasamanvitaḥ .\nsiddhyasiddhyornirvikāraḥ kartā sāttvika ucyate ||18-26||\nOne who performs his duty without assoc'
  -   `BG4.22` siva     (both) '4\n22\nyadṛcchālābhasantuṣṭo dvandvātīto vimatsaraḥ .\nsamaḥ siddhāvasiddhau ca kṛtvāpi na nibadhyate ||4-22||\n4.22 Content with what comes to him witho'
  -   `BG3.43` siva     (both) '3\n43\nevaṃ buddheḥ paraṃ buddhvā saṃstabhyātmānamātmanā .\njahi śatruṃ mahābāho kāmarūpaṃ durāsadam ||3-43||\n3.43 Thus knowing Him Who is superior to t'
  -   `BG4.22` raman    (both) '4\n22\nyadṛcchālābhasantuṣṭo dvandvātīto vimatsaraḥ .\nsamaḥ siddhāvasiddhau ca kṛtvāpi na nibadhyate ||4-22||\n4.22 Content with whatever chance may bri'
  - ✔ `BG2.48` sankar   (both) '2\n48\nyogasthaḥ kuru karmāṇi saṅgaṃ tyaktvā dhanañjaya .\nsiddhyasiddhyoḥ samo bhūtvā samatvaṃ yoga ucyate ||2-48||\n2.48 If action is not to be underta'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q23 [emotional-wellbeing]  **MISS**  — How can I stop caring so much about what other people think of me?
- expected: ['BG12.18', 'BG14.24', 'BG14.25']   found in top 5: none   first gold verse rank: 74
- word_overlap=0.33   gold_dist=0.524   top_dist=0.476   gap=+0.049   adjacent=none
- **gold says:**
  - `BG12.18` samaḥ śatrau ca mitre ca tathā mānāpamānayoḥ . śītoṣṇasukhaduḥkheṣu samaḥ saṅgavivarjitaḥ ||12-18|| || [raman] Sri Ramanuja did not comment on this sloka
  - `BG14.24` samaduḥkhasukhaḥ svasthaḥ samaloṣṭāśmakāñcanaḥ . tulyapriyāpriyo dhīrastulyanindātmasaṃstutiḥ ||14-24|| || [raman] 14.24 - 14.25 He who is 'alike in pleasure and pain,' namely, whose mind is eal in pleasure and pain; 'who dwells in his self,' namely, who dwell
  - `BG14.25` mānāpamānayostulyastulyo mitrāripakṣayoḥ . sarvārambhaparityāgī guṇātītaḥ sa ucyate ||14-25|| || [raman] 14.24 - 14.25 He who is 'alike in pleasure and pain,' namely, whose mind is eal in pleasure and pain; 'who dwells in his self,' namely, who dwells in his s
- **retrieved top 5:**
  -   `BG16.18` siva     (both) '16\n18\nahaṃkāraṃ balaṃ darpaṃ kāmaṃ krodhaṃ ca saṃśritāḥ .\nmāmātmaparadeheṣu pradviṣanto.abhyasūyakāḥ ||16-18||\n16.18 Given over to egoism, power, hau'
  -   `BG16.17` prabhu   (both) '16\n17\nātmasambhāvitāḥ stabdhā dhanamānamadānvitāḥ .\nyajante nāmayajñaiste dambhenāvidhipūrvakam ||16-17||\nSelf-complacent and always impudent, delude'
  -   `BG6.25` prabhu   (both) '6\n25\nśanaiḥ śanairuparamed buddhyā dhṛtigṛhītayā .\nātmasaṃsthaṃ manaḥ kṛtvā na kiñcidapi cintayet ||6-25||\nGradually, step by step, one should become'
  -   `BG12.7` raman    (both) "12\n7\nteṣāmahaṃ samuddhartā mṛtyusaṃsārasāgarāt .\nbhavāmi nacirātpārtha mayyāveśitacetasām ||12-7||\n12.6 - 12.7 But those who, with a mind 'focused on"
  -   `BG9.22` abhinav  (both) '9\n22\nananyāścintayanto māṃ ye janāḥ paryupāsate .\nteṣāṃ nityābhiyuktānāṃ yogakṣemaṃ vahāmyaham ||9-22||\n9.22 Ananyah etc. [See for example] those who'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q24 [emotional-wellbeing]  **MISS**  — How do I overcome jealousy and envy towards others?
- expected: ['BG12.13', 'BG18.53']   found in top 5: none   first gold verse rank: 38
- word_overlap=0.20   gold_dist=0.519   top_dist=0.433   gap=+0.086   adjacent=['BG12.15~BG12.13']
- **gold says:**
  - `BG12.13` adveṣṭā sarvabhūtānāṃ maitraḥ karuṇa eva ca . nirmamo nirahaṅkāraḥ samaduḥkhasukhaḥ kṣamī ||12-13|| || [raman] 12.13 - 12.14 In these and succeeding verses the Lord mentions the nature of the Karma Yogi who adores Him through his works. In other words the Bhak
  - `BG18.53` ahaṃkāraṃ balaṃ darpaṃ kāmaṃ krodhaṃ parigraham . vimucya nirmamaḥ śānto brahmabhūyāya kalpate ||18-53|| || [raman] 18.51 - 18.53 'Endowed with a purified understanding' means endowed with the Buddhi capable of understanding the self as it is in reality; 'subd
- **retrieved top 5:**
  -   `BG16.18` siva     (both) '16\n18\nahaṃkāraṃ balaṃ darpaṃ kāmaṃ krodhaṃ ca saṃśritāḥ .\nmāmātmaparadeheṣu pradviṣanto.abhyasūyakāḥ ||16-18||\n16.18 Given over to egoism, power, hau'
  -   `BG12.15` siva     (both) '12\n15\nyasmānnodvijate loko lokānnodvijate ca yaḥ .\nharṣāmarṣabhayodvegairmukto yaḥ sa ca me priyaḥ ||12-15||\n12.15 He by whom the world is not agitat'
  -   `BG16.18` raman    (both) '16\n18\nahaṃkāraṃ balaṃ darpaṃ kāmaṃ krodhaṃ ca saṃśritāḥ .\nmāmātmaparadeheṣu pradviṣanto.abhyasūyakāḥ ||16-18||\n16.18 They depend on their egoism in t'
  -   `BG16.18` sankar   (both) '16\n18\nahaṃkāraṃ balaṃ darpaṃ kāmaṃ krodhaṃ ca saṃśritāḥ .\nmāmātmaparadeheṣu pradviṣanto.abhyasūyakāḥ ||16-18||\n16.18 Ahankaram, egotism-that which co'
  -   `BG9.1` siva     (both) '9\n1\nśrībhagavānuvāca .\nidaṃ tu te guhyatamaṃ pravakṣyāmyanasūyave .\njñānaṃ vijñānasahitaṃ yajjñātvā mokṣyase.aśubhāt ||9-1||\n9.1 The Blessed Lord sai'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q25 [duty-and-work]  **MISS**  — Is it bad to work for money and success?
- expected: ['BG3.19', 'BG2.47']   found in top 5: none   first gold verse rank: 38
- word_overlap=0.33   gold_dist=0.522   top_dist=0.437   gap=+0.085   adjacent=none
- **gold says:**
  - `BG3.19` tasmādasaktaḥ satataṃ kāryaṃ karma samācara . asakto hyācarankarma paramāpnoti pūruṣaḥ ||3-19|| || [raman] 3.19 Therefore, considering that work has to be performed with detachment, you perform it, considering yourself a non-agent. This will be declared in the
  - `BG2.47` karmaṇyevādhikāraste mā phaleṣu kadācana . mā karmaphalaheturbhūrmā te saṅgo.astvakarmaṇi ||2-47|| || [raman] 2.47 As for obligatory, occasional and desiderative acts taught in the Vedas and associated with some result or other, you, an aspirant established in
- **retrieved top 5:**
  -   `BG12.10` prabhu   (both) '12\n10\nabhyāse.apyasamartho.asi matkarmaparamo bhava .\nmadarthamapi karmāṇi kurvansiddhimavāpsyasi ||12-10||\nIf you cannot practice the regulations of'
  -   `BG18.26` prabhu   (both) '18\n26\nmuktasaṅgo.anahaṃvādī dhṛtyutsāhasamanvitaḥ .\nsiddhyasiddhyornirvikāraḥ kartā sāttvika ucyate ||18-26||\nOne who performs his duty without assoc'
  -   `BG3.9` raman    (both) '3\n9\nyajñārthātkarmaṇo.anyatra loko.ayaṃ karmabandhanaḥ .\ntadarthaṃ karma kaunteya muktasaṅgaḥ samācara ||3-9||\n3.9 The world is imprisoned by the bon'
  -   `BG4.12` siva     (both) '4\n12\nkāṅkṣantaḥ karmaṇāṃ siddhiṃ yajanta iha devatāḥ .\nkṣipraṃ hi mānuṣe loke siddhirbhavati karmajā ||4-12||\n4.12 Those who long for success in acti'
  -   `BG18.27` prabhu   (both) '18\n27\nrāgī karmaphalaprepsurlubdho hiṃsātmako.aśuciḥ .\nharṣaśokānvitaḥ kartā rājasaḥ parikīrtitaḥ ||18-27||\nThe worker who is attached to work and th'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q26 [mind-and-discipline]  **BURIED**  — How to find inner peace and calm in a noisy, chaotic world?
- expected: ['BG2.70', 'BG2.71']   found in top 5: none   first gold verse rank: 11
- word_overlap=0.29   gold_dist=0.483   top_dist=0.402   gap=+0.081   adjacent=none
- **gold says:**
  - `BG2.70` āpūryamāṇamacalapratiṣṭhaṃ samudramāpaḥ praviśanti yadvat . tadvatkāmā yaṃ praviśanti sarve sa śāntimāpnoti na kāmakāmī  || [raman] 2.70 The river waters enter into the sea which is full by itself and is thus the same, i.e., unchanging in shape. The sea exhibi
  - `BG2.71` vihāya kāmānyaḥ sarvānpumāṃścarati niḥspṛhaḥ . nirmamo nirahaṅkāraḥ sa śāntimadhigacchati ||2-71|| || [raman] 2.71 What are desired, they are called the objects of desire. These are sound and other sense-objects. The person, who wants peace must abandon all se
- **retrieved top 5:**
  -   `BG6.10` siva     (both) '6\n10\nyogī yuñjīta satatamātmānaṃ rahasi sthitaḥ .\nekākī yatacittātmā nirāśīraparigrahaḥ ||6-10||\n6.10 Let the Yogi try constantly to keep the mind st'
  -   `BG2.66` siva     (both) '2\n66\nnāsti buddhirayuktasya na cāyuktasya bhāvanā .\nna cābhāvayataḥ śāntiraśāntasya kutaḥ sukham ||2-66||\n2.66 There is no knowledge of the Self to t'
  -   `BG2.66` prabhu   (both) '2\n66\nnāsti buddhirayuktasya na cāyuktasya bhāvanā .\nna cābhāvayataḥ śāntiraśāntasya kutaḥ sukham ||2-66||\nOne who is not connected with the Supreme ['
  -   `BG14.17` prabhu   (both) '14\n17\nsattvātsañjāyate jñānaṃ rajaso lobha eva ca .\npramādamohau tamaso bhavato.ajñānameva ca ||14-17||\nFrom the mode of goodness, real knowledge dev'
  -   `BG5.12` prabhu   (both) '5\n12\nyuktaḥ karmaphalaṃ tyaktvā śāntimāpnoti naiṣṭhikīm .\nayuktaḥ kāmakāreṇa phale sakto nibadhyate ||5-12||\nThe steadily devoted soul attains unadul'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q27 [practical-life]  **MISS**  — How should I treat people who act disrespectfully or unkindly to me?
- expected: ['BG12.13', 'BG5.18']   found in top 5: none   first gold verse rank: None
- word_overlap=0.50   gold_dist=0.508   top_dist=0.434   gap=+0.074   adjacent=none
- **gold says:**
  - `BG12.13` adveṣṭā sarvabhūtānāṃ maitraḥ karuṇa eva ca . nirmamo nirahaṅkāraḥ samaduḥkhasukhaḥ kṣamī ||12-13|| || [raman] 12.13 - 12.14 In these and succeeding verses the Lord mentions the nature of the Karma Yogi who adores Him through his works. In other words the Bhak
  - `BG5.18` vidyāvinayasampanne brāhmaṇe gavi hastini . śuni caiva śvapāke ca paṇḍitāḥ samadarśinaḥ ||5-18|| || [raman] 5.18 The sages are those who know the real nature of the self in all beings. They see the selves to be of the same nature, though they are perceived in 
- **retrieved top 5:**
  -   `BG2.34` raman    (both) '2\n34\nakīrtiṃ cāpi bhūtāni kathayiṣyanti te.avyayām .\nsambhāvitasya cākīrtirmaraṇādatiricyate ||2-34||\n2.34 You will then incur not merely the loss of'
  -   `BG11.44` prabhu   (both) '11\n44\ntasmātpraṇamya praṇidhāya kāyaṃ prasādaye tvāmahamīśamīḍyam .\npiteva putrasya sakheva sakhyuḥ priyaḥ priyāyārhasi deva soḍhum ||11-44||\nYou are'
  -   `BG2.34` prabhu   (both) '2\n34\nakīrtiṃ cāpi bhūtāni kathayiṣyanti te.avyayām .\nsambhāvitasya cākīrtirmaraṇādatiricyate ||2-34||\nPeople will always speak of your infamy, and fo'
  -   `BG1.45` prabhu   (both) '1\n45\naho bata mahatpāpaṃ kartuṃ vyavasitā vayam .\nyadrājyasukhalobhena hantuṃ svajanamudyatāḥ ||1-45||\nBetter for me if the sons of Dhṛtarāṣṭra, weap'
  -   `BG3.30` abhinav  (both) '3\n30\nmayi sarvāṇi karmāṇi saṃnyasyādhyātmacetasā .\nnirāśīrnirmamo bhūtvā yudhyasva vigatajvaraḥ ||3-30||\n3.30 Mayi etc.  You should perform  the  wor'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q28 [mind-and-discipline]  **PARTIAL**  — What is the best way to meditate if I cannot sit still?
- expected: ['BG6.11', 'BG6.12', 'BG6.13', 'BG6.26']   found in top 5: ['BG6.13']   first gold verse rank: 1
- word_overlap=1.00   gold_dist=0.388   top_dist=0.388   gap=+0.000   adjacent=['BG6.13~BG6.11', 'BG6.13~BG6.12', 'BG6.16~BG6.13']
- **gold says:**
  - `BG6.11` śucau deśe pratiṣṭhāpya sthiramāsanamātmanaḥ . nātyucchritaṃ nātinīcaṃ cailājinakuśottaram ||6-11|| || [raman] 6.11 - 6.12 'In a clean spot,' i.e., in a spot pure in itself, not owned or controlled by impure persons and untouched by impure things; having 'esta
  - `BG6.12` tatraikāgraṃ manaḥ kṛtvā yatacittendriyakriyaḥ . upaviśyāsane yuñjyādyogamātmaviśuddhaye ||6-12|| || [raman] 6.11 - 6.12 'In a clean spot,' i.e., in a spot pure in itself, not owned or controlled by impure persons and untouched by impure things; having 'establ
  - `BG6.13` samaṃ kāyaśirogrīvaṃ dhārayannacalaṃ sthiraḥ . samprekṣya nāsikāgraṃ svaṃ diśaścānavalokayan ||6-13|| || [raman] 6.13 - 6.14 Keeping the trunk, head and neck erect and motionless; well seated in order to be steady; looking not in any direction but gazing at th
  - `BG6.26` yato yato niścarati manaścañcalamasthiram . tatastato niyamyaitadātmanyeva vaśaṃ nayet ||6-26|| || [raman] 6.26 Wherever the mind, on account of its fickle and unsteady nature, wanders, because of its proclivity to sense-objects, he should, subduing the mind e
- **retrieved top 5:**
  - ✔ `BG6.13` siva     (both) '6\n13\nsamaṃ kāyaśirogrīvaṃ dhārayannacalaṃ sthiraḥ .\nsamprekṣya nāsikāgraṃ svaṃ diśaścānavalokayan ||6-13||\n6.13 Let him firmly hold his body, head an'
  -   `BG12.12` prabhu   (both) '12\n12\nśreyo hi jñānamabhyāsājjñānāddhyānaṃ viśiṣyate .\ndhyānātkarmaphalatyāgastyāgācchāntiranantaram ||12-12||\nIf you cannot take to this practice, t'
  -   `BG18.52` siva     (both) '18\n52\nviviktasevī laghvāśī yatavākkāyamānasaḥ .\ndhyānayogaparo nityaṃ vairāgyaṃ samupāśritaḥ ||18-52||\n18.52 Dwelling in solitude, eating but little,'
  -   `BG2.66` siva     (both) '2\n66\nnāsti buddhirayuktasya na cāyuktasya bhāvanā .\nna cābhāvayataḥ śāntiraśāntasya kutaḥ sukham ||2-66||\n2.66 There is no knowledge of the Self to t'
  -   `BG6.16` siva     (both) '6\n16\nnātyaśnatastu yogo.asti na caikāntamanaśnataḥ .\nna cātisvapnaśīlasya jāgrato naiva cārjuna ||6-16||\n6.16 Verily Yoga is not possible for him who'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q29 [philosophy-and-life]  **PARTIAL**  — Why do good people suffer and bad things happen in life?
- expected: ['BG4.17', 'BG14.16']   found in top 5: ['BG4.17']   first gold verse rank: 5
- word_overlap=0.83   gold_dist=0.471   top_dist=0.453   gap=+0.018   adjacent=['BG14.17~BG14.16', 'BG14.15~BG14.16']
- **gold says:**
  - `BG4.17` karmaṇo hyapi boddhavyaṃ boddhavyaṃ ca vikarmaṇaḥ . akarmaṇaśca boddhavyaṃ gahanā karmaṇo gatiḥ ||4-17|| || [raman] 4.17 There is something which ought to be known in regard to action (Karma) which forms the means of attaining release. So also is the case in r
  - `BG14.16` karmaṇaḥ sukṛtasyāhuḥ sāttvikaṃ nirmalaṃ phalam . rajasastu phalaṃ duḥkhamajñānaṃ tamasaḥ phalam ||14-16|| || [raman] 14.16 Thus, the 'fruit of a good deed,' namely, disinterested work in the form of My worship, performed by one who dies when Sattva prevails -
- **retrieved top 5:**
  -   `BG14.17` prabhu   (both) '14\n17\nsattvātsañjāyate jñānaṃ rajaso lobha eva ca .\npramādamohau tamaso bhavato.ajñānameva ca ||14-17||\nFrom the mode of goodness, real knowledge dev'
  -   `BG2.34` prabhu   (both) '2\n34\nakīrtiṃ cāpi bhūtāni kathayiṣyanti te.avyayām .\nsambhāvitasya cākīrtirmaraṇādatiricyate ||2-34||\nPeople will always speak of your infamy, and fo'
  -   `BG14.15` prabhu   (both) '14\n15\nrajasi pralayaṃ gatvā karmasaṅgiṣu jāyate .\ntathā pralīnastamasi mūḍhayoniṣu jāyate ||14-15||\nWhen one dies in the mode of passion, he takes bi'
  -   `BG18.12` prabhu   (both) '18\n12\naniṣṭamiṣṭaṃ miśraṃ ca trividhaṃ karmaṇaḥ phalam .\nbhavatyatyāgināṃ pretya na tu saṃnyāsināṃ kvacit ||18-12||\nFor one who is not renounced, the'
  - ✔ `BG4.17` abhinav  (both) '4\n17\nkarmaṇo hyapi boddhavyaṃ boddhavyaṃ ca vikarmaṇaḥ .\nakarmaṇaśca boddhavyaṃ gahanā karmaṇo gatiḥ ||4-17||\n4.16-17 Kim  karma etc.  Karmanah  etc.'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q30 [mind-and-discipline]  **BURIED**  — How to develop self-discipline and good habits?
- expected: ['BG6.5', 'BG6.17']   found in top 5: none   first gold verse rank: 10
- word_overlap=0.80   gold_dist=0.504   top_dist=0.472   gap=+0.031   adjacent=none
- **gold says:**
  - `BG6.5` uddharedātmanātmānaṃ nātmānamavasādayet . ātmaiva hyātmano bandhurātmaiva ripurātmanaḥ ||6-5|| || [raman] 6.5 By the self (Atman), i.e., by the mind, which is unattached to sense-objects, one should raise the self. One should not allow the self to sink by a mi
  - `BG6.17` yuktāhāravihārasya yuktaceṣṭasya karmasu . yuktasvapnāvabodhasya yogo bhavati duḥkhahā ||6-17|| || [raman] 6.17 The 'yoga which destroys all sorrows,' i.e., unties bondages, is successfully practised by him who is temperate in eating and recreation, temperate 
- **retrieved top 5:**
  -   `BG12.12` prabhu   (both) '12\n12\nśreyo hi jñānamabhyāsājjñānāddhyānaṃ viśiṣyate .\ndhyānātkarmaphalatyāgastyāgācchāntiranantaram ||12-12||\nIf you cannot take to this practice, t'
  -   `BG12.12` raman    (both) '12\n12\nśreyo hi jñānamabhyāsājjñānāddhyānaṃ viśiṣyate .\ndhyānātkarmaphalatyāgastyāgācchāntiranantaram ||12-12||\n12.12 More than the practice of rememb'
  -   `BG6.10` siva     (both) '6\n10\nyogī yuñjīta satatamātmānaṃ rahasi sthitaḥ .\nekākī yatacittātmā nirāśīraparigrahaḥ ||6-10||\n6.10 Let the Yogi try constantly to keep the mind st'
  -   `BG12.19` prabhu   (both) '12\n19\ntulyanindāstutirmaunī santuṣṭo yena kenacit .\naniketaḥ sthiramatirbhaktimānme priyo naraḥ ||12-19||\nWho is satisfied with anything, who is indi'
  -   `BG18.39` siva     (both) '18\n39\nyadagre cānubandhe ca sukhaṃ mohanamātmanaḥ .\nnidrālasyapramādotthaṃ tattāmasamudāhṛtam ||18-39||\n18.39 That happiness which at first as well a'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q31 [duty-and-work]  **BURIED**  — Is it better to quit everything and become a monk, or stay in society?
- expected: ['BG5.2', 'BG3.4']   found in top 5: none   first gold verse rank: 10
- word_overlap=0.43   gold_dist=0.425   top_dist=0.423   gap=+0.001   adjacent=['BG3.7~BG3.4']
- **gold says:**
  - `BG5.2` śrībhagavānuvāca . saṃnyāsaḥ karmayogaśca niḥśreyasakarāvubhau . tayostu karmasaṃnyāsātkarmayogo viśiṣyate ||5-2|| || [raman] 5.2 The Lord said  Even while granting that some persons are competent for the practice of Jnana Yoga exclusively, it has to be conced
  - `BG3.4` na karmaṇāmanārambhānnaiṣkarmyaṃ puruṣo.aśnute . na ca saṃnyasanādeva siddhiṃ samadhigacchati ||3-4|| || [raman] 3.4 Not by non-performance of the acts prescribed by the scriptures, does a person attain freedom from Karma, i.e., Jnana Yoga; nor by ceasing to p
- **retrieved top 5:**
  -   `BG2.34` prabhu   (both) '2\n34\nakīrtiṃ cāpi bhūtāni kathayiṣyanti te.avyayām .\nsambhāvitasya cākīrtirmaraṇādatiricyate ||2-34||\nPeople will always speak of your infamy, and fo'
  -   `BG3.7` prabhu   (both) '3\n7\nyastvindriyāṇi manasā niyamyārabhate.arjuna .\nkarmendriyaiḥ karmayogamasaktaḥ sa viśiṣyate ||3-7||\nOn the other hand, if a sincere person tries t'
  -   `BG18.11` prabhu   (both) '18\n11\nna hi dehabhṛtā śakyaṃ tyaktuṃ karmāṇyaśeṣataḥ .\nyastu karmaphalatyāgī sa tyāgītyabhidhīyate ||18-11||\nIt is indeed impossible for an embodied'
  -   `BG3.8` prabhu   (both) '3\n8\nniyataṃ kuru karma tvaṃ karma jyāyo hyakarmaṇaḥ .\nśarīrayātrāpi ca te na prasiddhyedakarmaṇaḥ ||3-8||\nPerform your prescribed duty, for doing so'
  -   `BG3.35` prabhu   (both) '3\n35\nśreyānsvadharmo viguṇaḥ paradharmātsvanuṣṭhitāt .\nsvadharme nidhanaṃ śreyaḥ paradharmo bhayāvahaḥ ||3-35||\nIt is far better to discharge one’s p'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q32 [emotional-wellbeing]  **BURIED**  — How can I overcome ego and pride when I achieve success?
- expected: ['BG18.53', 'BG13.7']   found in top 5: none   first gold verse rank: 6
- word_overlap=0.50   gold_dist=0.443   top_dist=0.424   gap=+0.019   adjacent=none
- **gold says:**
  - `BG18.53` ahaṃkāraṃ balaṃ darpaṃ kāmaṃ krodhaṃ parigraham . vimucya nirmamaḥ śānto brahmabhūyāya kalpate ||18-53|| || [raman] 18.51 - 18.53 'Endowed with a purified understanding' means endowed with the Buddhi capable of understanding the self as it is in reality; 'subd
  - `BG13.7` icchā dveṣaḥ sukhaṃ duḥkhaṃ saṃghātaścetanā dhṛtiḥ . etatkṣetraṃ samāsena savikāramudāhṛtam ||13-7|| || [raman] 13.6- 13.7 The 'great elements, the Ahankara, the Buddhi and the Avyakta' are substances that originate the Ksetra. The 'great elements' are the ear
- **retrieved top 5:**
  -   `BG18.26` prabhu   (both) '18\n26\nmuktasaṅgo.anahaṃvādī dhṛtyutsāhasamanvitaḥ .\nsiddhyasiddhyornirvikāraḥ kartā sāttvika ucyate ||18-26||\nOne who performs his duty without assoc'
  -   `BG6.36` prabhu   (both) '6\n36\nasaṃyatātmanā yogo duṣprāpa iti me matiḥ .\nvaśyātmanā tu yatatā śakyo.avāptumupāyataḥ ||6-36||\nFor one whose mind is unbridled, self-realization'
  -   `BG15.5` prabhu   (both) '15\n5\nnirmānamohā jitasaṅgadoṣā adhyātmanityā vinivṛttakāmāḥ .\ndvandvairvimuktāḥ sukhaduḥkhasaṃjñaira- gacchantyamūḍhāḥ padamavyayaṃ tat ||15-5||\nThos'
  -   `BG4.12` siva     (both) '4\n12\nkāṅkṣantaḥ karmaṇāṃ siddhiṃ yajanta iha devatāḥ .\nkṣipraṃ hi mānuṣe loke siddhirbhavati karmajā ||4-12||\n4.12 Those who long for success in acti'
  -   `BG15.5` siva     (both) '15\n5\nnirmānamohā jitasaṅgadoṣā adhyātmanityā vinivṛttakāmāḥ .\ndvandvairvimuktāḥ sukhaduḥkhasaṃjñaira- gacchantyamūḍhāḥ padamavyayaṃ tat ||15-5||\n15.5'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q34 [practical-life]  **BURIED**  — How to deal with burnout and mental exhaustion at work?
- expected: ['BG6.17', 'BG2.48']   found in top 5: none   first gold verse rank: 22
- word_overlap=0.60   gold_dist=0.544   top_dist=0.501   gap=+0.043   adjacent=none
- **gold says:**
  - `BG6.17` yuktāhāravihārasya yuktaceṣṭasya karmasu . yuktasvapnāvabodhasya yogo bhavati duḥkhahā ||6-17|| || [raman] 6.17 The 'yoga which destroys all sorrows,' i.e., unties bondages, is successfully practised by him who is temperate in eating and recreation, temperate 
  - `BG2.48` yogasthaḥ kuru karmāṇi saṅgaṃ tyaktvā dhanañjaya . siddhyasiddhyoḥ samo bhūtvā samatvaṃ yoga ucyate ||2-48|| || [raman] 2.48 Abandoning the attachment to kingdom, relatives etc., and established in Yoga, engage in war and such other activities. Perform these w
- **retrieved top 5:**
  -   `BG5.1` prabhu   (both) '5\n1\narjuna uvāca .\nsaṃnyāsaṃ karmaṇāṃ kṛṣṇa punaryogaṃ ca śaṃsasi .\nyacchreya etayorekaṃ tanme brūhi suniścitam ||5-1||\nArjuna said: O Kṛṣṇa, first o'
  -   `BG8.7` siva     (both) '8\n7\ntasmātsarveṣu kāleṣu māmanusmara yudhya ca .\nmayyarpitamanobuddhirmāmevaiṣyasyasaṃśayaḥ ||8-7||\n8.7 Therefore at all times remember Me only and f'
  -   `BG12.10` prabhu   (both) '12\n10\nabhyāse.apyasamartho.asi matkarmaparamo bhava .\nmadarthamapi karmāṇi kurvansiddhimavāpsyasi ||12-10||\nIf you cannot practice the regulations of'
  -   `BG9.21` siva     (both) '9\n21\nte taṃ bhuktvā svargalokaṃ viśālaṃ kṣīṇe puṇye martyalokaṃ viśanti .\nevaṃ trayīdharmamanuprapannā gatāgataṃ kāmakāmā labhante ||9-21||\n9.21 They'
  -   `BG3.26` prabhu   (both) '3\n26\nna buddhibhedaṃ janayedajñānāṃ karmasaṅginām .\njoṣayetsarvakarmāṇi vidvānyuktaḥ samācaran ||3-26||\nSo as not to disrupt the minds of ignorant me'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q35 [mind-and-discipline]  **MISS**  — How to stop overthinking and worrying about the past?
- expected: ['BG2.14', 'BG2.55']   found in top 5: none   first gold verse rank: None
- word_overlap=0.25   gold_dist=0.541   top_dist=0.473   gap=+0.068   adjacent=none
- **gold says:**
  - `BG2.14` mātrāsparśāstu kaunteya śītoṣṇasukhaduḥkhadāḥ . āgamāpāyino.anityāstāṃstitikṣasva bhārata ||2-14|| || [raman] 2.14 As sound, touch, form, taste and smell with their bases, are the effects of subtle elements (Tanmatras), they are called Matras. The contact with
  - `BG2.55` śrībhagavānuvāca . prajahāti yadā kāmānsarvānpārtha manogatān . ātmanyevātmanā tuṣṭaḥ sthitaprajñastadocyate ||2-55|| || [raman] 2.55 The Lord said  When a person is satisfied in himself with himself, i.e. when his mind depends on the self within himself; and 
- **retrieved top 5:**
  -   `BG6.39` prabhu   (both) '6\n39\netanme saṃśayaṃ kṛṣṇa chettumarhasyaśeṣataḥ .\ntvadanyaḥ saṃśayasyāsya chettā na hyupapadyate ||6-39||\nThis is my doubt, O Kṛṣṇa, and I ask You t'
  -   `BG2.26` abhinav  (both) '2\n26\natha cainaṃ nityajātaṃ nityaṃ vā manyase mṛtam .\ntathāpi tvaṃ mahābāho naivaṃ śocitumarhasi ||2-26||\n2.26 Atha va etc.  On the other hand if you'
  -   `BG8.7` raman    (both) '8\n7\ntasmātsarveṣu kāleṣu māmanusmara yudhya ca .\nmayyarpitamanobuddhirmāmevaiṣyasyasaṃśayaḥ ||8-7||\n8.7 Therefore, at all times, until your departure'
  -   `BG14.8` raman    (both) "14\n8\ntamastvajñānajaṃ viddhi mohanaṃ sarvadehinām .\npramādālasyanidrābhistannibadhnāti bhārata ||14-8||\n14.8 By 'false knowledge' is here to be under"
  -   `BG3.26` prabhu   (both) '3\n26\nna buddhibhedaṃ janayedajñānāṃ karmasaṅginām .\njoṣayetsarvakarmāṇi vidvānyuktaḥ samācaran ||3-26||\nSo as not to disrupt the minds of ignorant me'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q36 [philosophy-and-life]  **MISS**  — What is the true purpose of human life according to the Gita?
- expected: ['BG18.65', 'BG18.66', 'BG7.19']   found in top 5: none   first gold verse rank: None
- word_overlap=0.80   gold_dist=0.388   top_dist=0.333   gap=+0.055   adjacent=none
- **gold says:**
  - `BG18.65` manmanā bhava madbhakto madyājī māṃ namaskuru . māmevaiṣyasi satyaṃ te pratijāne priyo.asi me ||18-65|| || [raman] 18.65 What is enjoined in Vedanta texts such as 'I know the Great Person of the radiance of the sun, who is beyond this Prakrti. Knowing Him thus
  - `BG18.66` sarvadharmānparityajya māmekaṃ śaraṇaṃ vraja . ahaṃ tvāṃ sarvapāpebhyo mokṣyayiṣyāmi mā śucaḥ ||18-66|| || [raman] 18.66 'Relinishing all Dharmas means the complete relinishment of the sense of agency, possessiveness, fruits etc., in the practising of Karma, J
  - `BG7.19` bahūnāṃ janmanāmante jñānavānmāṃ prapadyate . vāsudevaḥ sarvamiti sa mahātmā sudurlabhaḥ ||7-19|| || [raman] 7.19 Further after passing through innumerable auspicious births, one gets the knowledge:  'I find my sole joy as a Sesa of Vasudeva. I find my essence
- **retrieved top 5:**
  -   `BG4.2` prabhu   (both) '4\n2\nevaṃ paramparāprāptamimaṃ rājarṣayo viduḥ .\nsa kāleneha mahatā yogo naṣṭaḥ parantapa ||4-2||\nThis supreme science was thus received through the c'
  -   `BG18.1` prabhu   (both) '18\n1\narjuna uvāca .\nsaṃnyāsasya mahābāho tattvamicchāmi veditum .\ntyāgasya ca hṛṣīkeśa pṛthakkeśiniṣūdana ||18-1||\nArjuna said: O mighty-armed one, I'
  -   `BG4.31` prabhu   (both) '4\n31\nyajñaśiṣṭāmṛtabhujo yānti brahma sanātanam .\nnāyaṃ loko.astyayajñasya kuto.anyaḥ kurusattama ||4-31||\nO best of the Kuru dynasty, without sacrif'
  -   `BG2.7` prabhu   (both) '2\n7\nkārpaṇyadoṣopahatasvabhāvaḥ pṛcchāmi tvāṃ dharmasammūḍhacetāḥ .\nyacchreyaḥ syānniścitaṃ brūhi tanme śiṣyaste.ahaṃ śādhi māṃ tvāṃ prapannam ||2-7|'
  -   `BG16.8` prabhu   (both) '16\n8\nasatyamapratiṣṭhaṃ te jagadāhuranīśvaram .\naparasparasambhūtaṃ kimanyatkāmahaitukam ||16-8||\nThey say that this world is unreal, with no foundat'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q38 [emotional-wellbeing]  **MISS**  — How can I stay calm when everything in my life goes wrong?
- expected: ['BG2.14', 'BG2.38', 'BG2.56']   found in top 5: none   first gold verse rank: 80
- word_overlap=0.33   gold_dist=0.522   top_dist=0.497   gap=+0.025   adjacent=none
- **gold says:**
  - `BG2.14` mātrāsparśāstu kaunteya śītoṣṇasukhaduḥkhadāḥ . āgamāpāyino.anityāstāṃstitikṣasva bhārata ||2-14|| || [raman] 2.14 As sound, touch, form, taste and smell with their bases, are the effects of subtle elements (Tanmatras), they are called Matras. The contact with
  - `BG2.38` sukhaduḥkhe same kṛtvā lābhālābhau jayājayau . tato yuddhāya yujyasva naivaṃ pāpamavāpsyasi ||2-38|| || [raman] 2.38 Thus, knowing the self to be eternal, different from the body and untouched by all corporeal alities, remaining unaffected by pleasure and pain
  - `BG2.56` duḥkheṣvanudvignamanāḥ sukheṣu vigataspṛhaḥ . vītarāgabhayakrodhaḥ sthitadhīrmunirucyate ||2-56|| || [raman] 2.56 Even when there are reasons for grief like separation from beloved ones, his mind is not perturbed, i.e., he is not aggrieved. He has no longing t
- **retrieved top 5:**
  -   `BG1.30` prabhu   (both) '1\n30\ngāṇḍīvaṃ sraṃsate hastāttvakcaiva paridahyate .\nna ca śaknomyavasthātuṃ bhramatīva ca me manaḥ ||1-30||\nI am now unable to stand here any longer'
  -   `BG6.10` siva     (both) '6\n10\nyogī yuñjīta satatamātmānaṃ rahasi sthitaḥ .\nekākī yatacittātmā nirāśīraparigrahaḥ ||6-10||\n6.10 Let the Yogi try constantly to keep the mind st'
  -   `BG9.21` prabhu   (both) '9\n21\nte taṃ bhuktvā svargalokaṃ viśālaṃ kṣīṇe puṇye martyalokaṃ viśanti .\nevaṃ trayīdharmamanuprapannā gatāgataṃ kāmakāmā labhante ||9-21||\nWhen they'
  -   `BG2.3` raman    (both) '2\n3\nklaibyaṃ mā sma gamaḥ pārtha naitattvayyupapadyate .\nkṣudraṃ hṛdayadaurbalyaṃ tyaktvottiṣṭha parantapa ||2-3||\n2.1 - 2.3 Sanjaya said - Lord said'
  -   `BG2.7` prabhu   (both) '2\n7\nkārpaṇyadoṣopahatasvabhāvaḥ pṛcchāmi tvāṃ dharmasammūḍhacetāḥ .\nyacchreyaḥ syānniścitaṃ brūhi tanme śiṣyaste.ahaṃ śādhi māṃ tvāṃ prapannam ||2-7|'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q39 [emotional-wellbeing]  **PARTIAL**  — How to cultivate true humility and avoid arrogance?
- expected: ['BG13.7', 'BG13.8', 'BG16.4']   found in top 5: ['BG13.8', 'BG16.4']   first gold verse rank: 3
- word_overlap=0.80   gold_dist=0.344   top_dist=0.344   gap=+0.000   adjacent=['BG13.8~BG13.7']
- **gold says:**
  - `BG13.7` icchā dveṣaḥ sukhaṃ duḥkhaṃ saṃghātaścetanā dhṛtiḥ . etatkṣetraṃ samāsena savikāramudāhṛtam ||13-7|| || [raman] 13.6- 13.7 The 'great elements, the Ahankara, the Buddhi and the Avyakta' are substances that originate the Ksetra. The 'great elements' are the ear
  - `BG13.8` amānitvamadambhitvamahiṃsā kṣāntirārjavam . ācāryopāsanaṃ śaucaṃ sthairyamātmavinigrahaḥ ||13-8|| || [raman] 13.8 'Amanitva' means freedom from superiority complex towards eminent people. 'Adambhitva':  'Dambha' is the practice of Dharma for winning fame as a 
  - `BG16.4` dambho darpo.abhimānaśca krodhaḥ pāruṣyameva ca . ajñānaṃ cābhijātasya pārtha sampadamāsurīm ||16-4|| || [raman] 16.4 'Dambha or pomposity' is the practice of Dharma for earning a reputation for righteousness. 'Arrogance' is the elation caused by the pleasures
- **retrieved top 5:**
  -   `BG18.53` siva     (both) '18\n53\nahaṃkāraṃ balaṃ darpaṃ kāmaṃ krodhaṃ parigraham .\nvimucya nirmamaḥ śānto brahmabhūyāya kalpate ||18-53||\n18.53 Having abandoned egoism, strengt'
  -   `BG13.12` siva     (both) '13\n12\nadhyātmajñānanityatvaṃ tattvajñānārthadarśanam .\netajjñānamiti proktamajñānaṃ yadato.anyathā ||13-12||\n13.12 Constancy in Self-knowledge, perce'
  -   `BG13.12` sankar   (both) '13\n12\nadhyātmajñānanityatvaṃ tattvajñānārthadarśanam .\netajjñānamiti proktamajñānaṃ yadato.anyathā ||13-12||\n13.12 Adhyatma-jnana-nityatvam, steadfas'
  - ✔ `BG13.8` siva     (both) '13\n8\namānitvamadambhitvamahiṃsā kṣāntirārjavam .\nācāryopāsanaṃ śaucaṃ sthairyamātmavinigrahaḥ ||13-8||\n13.8 Humility, unpretentiousness, non-injury,'
  - ✔ `BG16.4` raman    (both) "16\n4\ndambho darpo.abhimānaśca krodhaḥ pāruṣyameva ca .\najñānaṃ cābhijātasya pārtha sampadamāsurīm ||16-4||\n16.4 'Dambha or pomposity' is the practice"
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 

## Q40 [practical-life]  **BURIED**  — What does the Gita teach about loving and accepting all living beings?
- expected: ['BG5.18', 'BG6.32']   found in top 5: none   first gold verse rank: 9
- word_overlap=0.50   gold_dist=0.384   top_dist=0.352   gap=+0.032   adjacent=['BG5.15~BG5.18']
- **gold says:**
  - `BG5.18` vidyāvinayasampanne brāhmaṇe gavi hastini . śuni caiva śvapāke ca paṇḍitāḥ samadarśinaḥ ||5-18|| || [raman] 5.18 The sages are those who know the real nature of the self in all beings. They see the selves to be of the same nature, though they are perceived in 
  - `BG6.32` ātmaupamyena sarvatra samaṃ paśyati yo.arjuna . sukhaṃ vā yadi vā duḥkhaṃ sa yogī paramo mataḥ ||6-32|| || [raman] 6.32 (iv) He who - because of the similarity between his own self and other selves, as they are all constituted similarly of uncontracted knowled
- **retrieved top 5:**
  -   `BG9.26` prabhu   (both) '9\n26\npatraṃ puṣpaṃ phalaṃ toyaṃ yo me bhaktyā prayacchati .\ntadahaṃ bhaktyupahṛtamaśnāmi prayatātmanaḥ ||9-26||\nIf one offers Me with love and devoti'
  -   `BG18.46` prabhu   (both) '18\n46\nyataḥ pravṛttirbhūtānāṃ yena sarvamidaṃ tatam .\nsvakarmaṇā tamabhyarcya siddhiṃ vindati mānavaḥ ||18-46||\nBy worship of the Lord, who is the so'
  -   `BG18.69` raman    (both) '18\n69\nna ca tasmānmanuṣyeṣu kaścinme priyakṛttamaḥ .\nbhavitā na ca me tasmādanyaḥ priyataro bhuvi ||18-69||\n18.69 There never exists nor has existed'
  -   `BG5.15` prabhu   (both) '5\n15\nnādatte kasyacitpāpaṃ na caiva sukṛtaṃ vibhuḥ .\najñānenāvṛtaṃ jñānaṃ tena muhyanti jantavaḥ ||5-15||\nNor does the Supreme Lord assume anyone’s s'
  -   `BG15.7` prabhu   (both) '15\n7\nmamaivāṃśo jīvaloke jīvabhūtaḥ sanātanaḥ .\nmanaḥṣaṣṭhānīndriyāṇi prakṛtisthāni karṣati ||15-7||\nThe living entities in this conditioned world ar'
- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** 
