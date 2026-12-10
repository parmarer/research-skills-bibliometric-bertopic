import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fp='/mnt/project-files/bibliometric/fonts/ChulaCharasNewReg.ttf'
fm.fontManager.addfont(fp); name=fm.FontProperties(fname=fp).get_name()
plt.rcParams['font.family']=name
fig,ax=plt.subplots(figsize=(9,7.2)); ax.axis('off'); ax.set_xlim(0,100); ax.set_ylim(0,100)
def box(x,y,w,h,t,fs=12):
    ax.add_patch(plt.Rectangle((x,y),w,h,fill=False,lw=1.2))
    ax.text(x+w/2,y+h/2,t,ha='center',va='center',fontsize=fs,wrap=True)
def arr(x1,y1,x2,y2): ax.annotate('',xy=(x2,y2),xytext=(x1,y1),arrowprops=dict(arrowstyle='->',lw=1.2))
for y,t in [(84,'Identification'),(50,'Screening'),(10,'Included')]:
    ax.text(2,y,t,rotation=90,va='center',fontsize=13)
box(8,78,42,14,'Records identified from Scopus\n(journal articles, English, 2007 onwards,\nSocial Sciences and Psychology)\nn = 796')
box(58,78,38,14,'Records removed before screening\nDuplicate records: n = 1\nNo abstract (criterion 9): n = 1')
arr(50,85,58,85)
box(8,52,42,14,'Records screened on title and abstract\nn = 794')
arr(29,78,29,66)
box(58,40,38,26,'Records excluded: n = 614\nPopulation not eligible: n = 339\nOutcome not eligible: n = 159\nPopulation and outcome\nnot eligible: n = 116',)
arr(50,59,58,59)
ax.add_patch(plt.Rectangle((58,18),38,16,fill=False,lw=1,ls='--'))
ax.text(77,26,'Note: 90 records first rated uncertain\nwere resolved on title and abstract\n(38 included, 52 excluded)',ha='center',va='center',fontsize=11)
box(8,3,42,14,'Studies included in the bibliometric\nanalysis and topic modelling\nn = 180')
arr(29,52,29,17)
plt.savefig('/mnt/project-files/manuscript/figures/Fig1_PRISMA_flow.png',dpi=300,bbox_inches='tight')
