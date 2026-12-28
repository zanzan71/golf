NN="\u202f"
def fr(s):
    for p in (" :"," ?"," !"," ;"): s=s.replace(p,NN+p[1])
    return s.replace("'","’")
MINT=(139,207,184); PEACH=(240,186,140); BLUE=(143,184,240); LILAC=(196,181,240)
R1=dict(id="r1", photo="nuit-projecteur.jpg", label="LA VIE DE CLUB · ÉPISODE 1",
 title=("Président de club,","un samedi."),
 notifs=[("07:12","Groupe parents U11","GP",MINT,"Quelqu'un peut prendre Noah ce matin ?"),
         ("07:46","Mairie","MA",BLUE,"Terrain B fermé ce week-end. Arrêté pour gel."),
         ("08:20","Coach U13","KB",PEACH,"On est 7. On joue à 8. Tu as quelqu'un ?"),
         ("08:52","Buvette","BU",LILAC,"Personne pour la buvette. On ouvre quand même ?"),
         ("09:30","District","DI",BLUE,"Arbitre absent pour le match U15 de 14 h."),
         ("10:41","Trésorier","JD",MINT,"Encore 14 cotisations en retard."),
         ("12:05","Papa de Lucas","PL",PEACH,"Pourquoi mon fils n'a pas joué ?"),
         ("14:18","Secrétaire","CL",LILAC,"La licence de Yanis bloque : il manque une pièce."),
         ("16:57","Maman d'Emma","ME",MINT,"Les maillots, c'est qui qui les lave cette semaine ?"),
         ("19:30","Seniors","SE",PEACH,"On a gagné 3-1. Tu viens au club-house ?")],
 punch=("Tous les samedis.","Et il est bénévole."),
 share=("Envoie-le à ton président.","Et dis-lui merci."))
R2=dict(id="r2", photo="educateur-enfants.jpg", label="LA VIE DE CLUB · ÉPISODE 2",
 title=("Éducateur U9,","un mercredi."),
 notifs=[("12:58","Maman de Léo","ML",PEACH,"Il a oublié ses protège-tibias, vous en avez ?"),
         ("13:15","Groupe parents U9","GP",MINT,"Il pleut. L'entraînement est maintenu ?"),
         ("13:40","Papa de Hugo","PH",BLUE,"Il peut jouer attaquant samedi ?"),
         ("14:02","Responsable matériel","RM",LILAC,"Les ballons sont dégonflés et la pompe a disparu."),
         ("14:20","Maman d'Inès","MI",PEACH,"On sera en retard, on arrive pour la fin."),
         ("15:05","Papy de Tom","PT",MINT,"Je peux filmer ? C'est pour la famille."),
         ("16:30","Groupe parents U9","GP",MINT,"Qui emmène samedi ? Il manque 2 voitures."),
         ("17:12","Papa de Lucas","PL",BLUE,"Pourquoi il était remplaçant ?"),
         ("18:45","Président","PR",LILAC,"Tu peux faire la buvette samedi ?"),
         ("20:30","Maman de Léo","ML",PEACH,"Vous avez retrouvé les protège-tibias ?")],
 punch=("Tous les mercredis.","Bénévole, lui aussi."),
 share=("Envoie-le à ton éducateur.","Et dis-lui merci."))
END=("Chaque maillon compte.","L'appli des clubs de foot amateur","ELAZYO.FR · LIEN EN BIO")
# styles : (famille, graisse, taille, interligne, interlettrage em, largeur, lignes max, nowrap)
GS="'General Sans'"; GM="'Geist Mono'"
ST=dict(label=(GM,500,28,34,.06,930,1,True), title=(GS,500,92,92,-.045,940,1,True),
 sender=(GS,600,31,38,-.01,560,1,True), time=(GM,500,26,32,.02,130,1,True), ini=(GS,600,27,34,0,80,1,True),
 msg=(GS,400,36,47,-.01,700,3,False), punch=(GS,500,96,96,-.045,936,2,False), share=(GS,500,78,80,-.04,936,2,False),
 end1=(GS,500,64,70,-.04,936,1,True), end2=(GS,400,34,44,-.01,936,1,True), end3=(GM,500,26,32,.06,936,1,True))
def sprites():
    out=[]
    for R in (R1,R2):
        r=R["id"]
        out+= [(f"{r}_label","label",R["label"]),(f"{r}_t1","title",R["title"][0]),(f"{r}_t2","title",R["title"][1]),
               (f"{r}_p1","punch",R["punch"][0]),(f"{r}_p2","punch",R["punch"][1]),(f"{r}_s1","share",R["share"][0]),(f"{r}_s2","share",R["share"][1])]
        for i,(tm,snd,ini,col,msg) in enumerate(R["notifs"]):
            out+=[(f"{r}_n{i}_snd","sender",snd),(f"{r}_n{i}_tm","time",tm),(f"{r}_n{i}_ini","ini",ini),(f"{r}_n{i}_msg","msg",msg)]
    out+=[("end1","end1",END[0]),("end2","end2",END[1]),("end3","end3",END[2])]
    return out
