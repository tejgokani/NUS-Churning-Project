#!/usr/bin/env python3
"""Builds churn_colab.ipynb from cells.py: runs every code cell in order (one shared namespace),
captures printed text, tables and matplotlib figures, and writes a Colab-ready notebook with outputs."""
import io, json, sys, base64, contextlib, traceback, os, runpy
HERE=os.path.dirname(os.path.abspath(__file__))
OUT=os.path.join(HERE,'..','churn_colab.ipynb')
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
cells=runpy.run_path(os.path.join(HERE,'cells.py'))['CELLS']
ns={'__name__':'__main__'}; nb_cells=[]; count=0
os.chdir(os.path.join(HERE,'..'))
def display_capture(outputs):
    def display(obj):
        if hasattr(obj,'to_html'):
            outputs.append({"output_type":"display_data","metadata":{},"data":{"text/html":obj.to_html(),"text/plain":obj.to_string()}})
        else:
            outputs.append({"output_type":"display_data","metadata":{},"data":{"text/plain":str(obj)}})
    return display
for kind,src in cells:
    src=src.strip('\n')
    if kind=='md':
        nb_cells.append({"cell_type":"markdown","metadata":{},"source":src.splitlines(True)}); continue
    count+=1; outputs=[]; buf=io.StringIO()
    ns['display']=display_capture(outputs)
    def show(*a,**k):
        s=buf.getvalue()
        if s: outputs.append({"output_type":"stream","name":"stdout","text":s}); buf.seek(0); buf.truncate()
        b=io.BytesIO(); plt.savefig(b,format='png',dpi=110,bbox_inches='tight'); plt.close('all')
        outputs.append({"output_type":"display_data","metadata":{},"data":{"image/png":base64.b64encode(b.getvalue()).decode(),"text/plain":"<Figure>"}})
    plt.show=show; ns['plt']=plt
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(src,f'<cell {count}>','exec'),ns)
    except Exception:
        print(traceback.format_exc()); sys.exit(f'cell {count} failed')
    s=buf.getvalue()
    if s: outputs.append({"output_type":"stream","name":"stdout","text":s})
    nb_cells.append({"cell_type":"code","execution_count":count,"metadata":{},"outputs":outputs,"source":src.splitlines(True)})
nb={"nbformat":4,"nbformat_minor":5,"metadata":{"colab":{"provenance":[]},"kernelspec":{"name":"python3","display_name":"Python 3"},"language_info":{"name":"python"}},"cells":nb_cells}
for i,c in enumerate(nb['cells']): c['id']=f'c{i:03d}'
json.dump(nb,open(OUT,'w'),indent=1)
json.dump({k:v for k,v in ns.items() if k.startswith('R_')},open(os.path.join(HERE,'results.json'),'w'),indent=1,default=str)
print('wrote',os.path.abspath(OUT),'cells',len(nb_cells))
