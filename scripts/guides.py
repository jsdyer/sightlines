"""Publish crawlable view indexes from the same snapshot as the map."""
from html import escape
import json
from urllib.parse import urlencode
from search_metadata import add_search_metadata

GROUPS = {
    'vancouver': ('vancouver','Vancouver public view cones','Pick a seawall, park, bridge or street and see which part of the Vancouver skyline its published view cone covers. Some viewpoints protect several distinct subjects.'),
    'ottawa': ('ottawa','Ottawa views of Parliament and the capital','Explore the Central Area key-view polygons and the Beechwood Cemetery viewshed in Ottawa’s Official Plan, Schedule C6-A. The plan also maps view sequences and height controls.'),
    'halifax-citadel': ('halifax','Halifax Citadel view planes','Trace the numbered view planes that originate at the Halifax Citadel. The municipal layer records each footprint separately. The Citadel ramparts have a separate set of planning provisions.'),
    'dartmouth-common': ('halifax','Dartmouth Common view planes','Explore the protected harbour views originating on the Dartmouth Common. Each numbered plane has its own outline in the regional municipality’s geographic layer.')
}


def document(tool, route, title, description, content, prefix):
    heading = escape(title)
    html = f'''<!doctype html>
<html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{heading} · Sightlines · CoolCode</title><meta name="description" content="{escape(description,quote=True)}">
<link rel="icon" href="{prefix}skyline.svg"><link rel="stylesheet" href="{prefix}style.css"></head><body data-tool-id="{escape(tool["id"])}"><a class="skip" href="#main">Skip to records</a>
<header class="mast"><a class="map-brand" href="{prefix}">Sightlines map</a><a href="https://coolcode.ca/">CoolCode.ca</a></header>
<main id="main" class="guide"><h1>{heading}</h1><p>{escape(description)}</p>{content}</main>
<footer><a href="{prefix}">Open the interactive map</a><a href="{escape(tool["source"])}">Source code</a></footer></body></html>'''
    return add_search_metadata(html,dict(tool,url=tool['url']+route,title=title,description=description),category='EducationalApplication')


def write_guides(stage, tool):
    data = json.loads((stage/'data/views.json').read_text())
    (stage/'data/refresh.json').write_text(json.dumps({'retrieved': data['retrieved']})+'\n')
    urls = ['', 'results/']
    groups = []
    folder = stage/'results'
    folder.mkdir()
    for slug,(key,title,description) in GROUPS.items():
        city=data['cities'][key]
        records=city['records']
        if key=='halifax':
            prefix='HFX_' if slug=='halifax-citadel' else 'DART_'
            records=[r for r in records if r['id'].startswith(prefix)]
        route=f'results/{slug}/'
        urls.append(route)
        groups.append(f'<li><a href="./{slug}/">{escape(title)}</a> <small>({len(records)} records)</small><p>{escape(description)}</p></li>')
        links=[]
        for record in records:
            record_id=record['id']
            query=escape(urlencode({'city':key,'view':record_id}),quote=True)
            label=f'{record["name"]} · {record.get("label", record_id)}'
            date=f' · Source date {record["date"]}' if record.get('date') else ''
            links.append(f'<li><a href="../../?{query}">{escape(label)}</a><p>{escape(record["description"])}</p><small><a href="{escape(record["url"],quote=True)}">Municipal source</a>{date}</small></li>')
        source=f'<p>Retrieved {data["retrieved"]} from <a href="{escape(city["layer"])}">{escape(city["publisher"])}</a>. <a href="{escape(city["policy"])}">Read the municipal planning guidance</a>.</p>'
        content=f'<p><a href="../">All locations</a></p><h2>{len(records)} mapped footprints</h2><ul>{"".join(links)}</ul>{source}'
        directory=folder/slug
        directory.mkdir()
        (directory/'index.html').write_text(document(tool,route,title,description,content,'../../'))
    sources='''<h2 id="sources">Sources and map context</h2>
<p>Contains information licensed under the <a href="https://opendata.vancouver.ca/pages/licence/">Open Government Licence – Vancouver</a>. The City supplies the <a href="https://opendata.vancouver.ca/explore/dataset/view-cones/">view cones</a>, <a href="https://opendata.vancouver.ca/explore/dataset/shoreline-2002/">approximate 2002 shoreline</a> and <a href="https://opendata.vancouver.ca/explore/dataset/local-area-boundary/">local area boundaries</a>. City view guidelines identify the viewing locations and subjects.</p>
<p>Contains information licensed under the <a href="https://data-hrm.hub.arcgis.com/pages/open-data-licence">Open Government Licence – Halifax</a>. Halifax Regional Municipality supplies the <a href="https://data-hrm.hub.arcgis.com/datasets/2d6aaec8751c4a83841679288f3757bb_0/explore">view plane polygons and source dates</a>. Harbour context uses the Province of Nova Scotia’s <a href="https://data.novascotia.ca/d/h8jb-hzrm">Nova Scotia Topographic DataBase water features</a> under the <a href="https://novascotia.ca/opendata/licence.asp">Nova Scotia Open Government Licence</a>.</p>
<p>Contains information licensed under the <a href="https://ottawa.ca/en/city-hall/open-transparent-and-accountable-government/open-data/open-data-licence-version-20">Open Government Licence – City of Ottawa</a>. Ottawa supplies the <a href="https://maps.ottawa.ca/arcgis/rest/services/OfficialPlan/MapServer/17">Central Area key-view polygons</a>, <a href="https://maps.ottawa.ca/arcgis/rest/services/OfficialPlan/MapServer/25">Beechwood viewshed</a> and <a href="https://maps.ottawa.ca/arcgis/rest/services/OfficialPlan/MapServer/15">viewing points</a>. Ottawa map context uses the <a href="https://data.ontario.ca/dataset/ontario-hydro-network-waterbody">Ontario Hydro Network</a> under the <a href="https://www.ontario.ca/page/open-government-licence-ontario">Open Government Licence – Ontario</a>.</p>
<p>Shorelines are generalized for display. Footprints retain the source vertices rounded to six decimal places. Area and north–south span use a local planar approximation. The maps display the horizontal footprint only. Municipal plans and survey elevations govern site-specific interpretations.</p>'''
    context_date=escape(data['cities']['ottawa']['context_retrieved'])
    content=f'<ul>{"".join(groups)}</ul>{sources}<p>Municipal records retrieved {data["retrieved"]}. Ottawa water context retrieved {context_date}.</p>'
    (folder/'index.html').write_text(document(tool,'results/','Protected view index','Browse protected views in Vancouver, Ottawa, Halifax and Dartmouth. Each record opens its footprint on the interactive map.',content,'../'))
    if tool['source']==f'https://github.com/jsdyer/{tool["id"]}':
        entries=''.join(f'<url><loc>https://coolcode.ca{tool["url"]}{url}</loc></url>\n' for url in urls)
        (stage/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+entries+'</urlset>\n')
