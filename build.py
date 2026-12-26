from pathlib import Path
import json,shutil,zipfile,subprocess

src=Path('build/source')
with zipfile.ZipFile('assets.zip') as z: z.extractall(src)
out=Path('成品')
out.mkdir(exist_ok=True)
dp=Path('build/data_pack')
rp=Path('build/resources')
for p in (dp,rp):
    if p.exists(): shutil.rmtree(p)
    p.mkdir(parents=True)
shutil.copytree(src/'resources/assets/jade_mahjong',rp/'assets/jade_mahjong')
shutil.copy(src/'art/pack.mcmeta',rp)
def js(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def write(p,text):
    p.parent.mkdir(exist_ok=True,parents=True)
    p.write_text(text+'\n',encoding='utf8')
write(dp/'pack.mcmeta',js(dict(pack=dict(min_format=[107,1],max_format=[107,1],description='翠玉麻将 · 四人对局 | /trigger mj set 1'))))
for k in ['load','tick']:
    write(dp/f'data/minecraft/tags/function/{k}.json',js({'values':['jade:'+k]}))
def fn(k,*lines):
    write(dp/f'data/jade/function/{k}.mcfunction','\n'.join(x for x in lines if x))
def setv(k,v):return f'scoreboard players set #{k} jade {v}'
def add(k,v):return f'scoreboard players {"add" if v>=0 else "remove"} #{k} jade {abs(v)}'
def op(k,v,sign='='):return f'scoreboard players operation #{k} jade {sign} #{v} jade'
def cond(test,cmd):
    return 'execute '+' '.join(('unless' if a.startswith('!') else 'if')+' score #'+a.lstrip('!').replace(':',' jade matches ') for a in test.split())+' run '+cmd
def call(k):return 'function jade:'+k
def tell(sel,msg,color='gold'):return 'tellraw '+sel+' '+js(dict(text=msg,color=color))
def button(text,n,color='green'):
    return dict(text='  ['+text+']',color=color,click_event=dict(action='run_command',command=f'/trigger mj set {n}'))
def store(k,v):return f'execute store result storage jade:g {k} int 1 run scoreboard players get #{v} jade'
def macro(k,path='args'):return call(k)+' with storage jade:g '+path
def data(path,val):return 'data modify storage jade:g '+path+' set value '+val
tiles=[f'{i%9+1}{"万筒索"[i//9]}' for i in range(27)]+['东风','南风','西风','北风','红中','发财','白板']
winds='东南西北'
T=range(34)
S=range(4)
assets=rp/'assets/jade_mahjong'
# Extend the legs below the seat, leaving the cushion and back unchanged.
lift=.6
chair=assets/'models/item/chair.json'
wood=json.loads(chair.read_bytes())
for cube in wood['elements']:
    if cube['from'][1]==-4:
        cube['from'][1]-=16*lift
    elif cube['to'][1]<0:
        for k in ('from','to'):cube[k][1]-=16*lift
write(chair,js(wood))
icons=[chr(0xe100+i) for i in T]
(assets/'textures/font').mkdir(parents=True,exist_ok=True)
subprocess.run(['powershell','-ExecutionPolicy','Bypass','-File','faces.ps1'],check=True)
write(assets/'font/river.json',js(dict(providers=[dict(type='bitmap',file='jade_mahjong:font/river.png',height=24,ascent=15,chars=[''.join(icons[:17]),''.join(icons[17:])])])))
near='@a[tag=jade.player,distance=..12]'
center='@e[type=marker,tag=jade.center,limit=1]'
def player(s):return f'@a[tag=jade.player,scores={{jade.seat={s}}},distance=..12]'
modes=[
 ('翠玉休闲','136 张，可吃碰杠、点炮。振听与无役只提示。'),
 ('日麻简化','136 张，东场。有役才能胡，振听禁荣和。无立直、宝牌与计分。'),
 ('川麻定缺','108 张，不吃。自动定缺最少的一门，优先打缺门。首家胡牌即结束。'),
 ('广东自摸','136 张，可吃碰杠。只许自摸，不接炮，无花牌和马。')]
def mode_set(i):return [setv('mode',i),data('mode',js(modes[i][0]))]
def rules_menu(current):
    return js(dict(type='minecraft:multi_action',title='玩法设置 · '+modes[current][0],pause=False,columns=2,
        body=[dict(type='minecraft:plain_message',width=300,contents=[
           dict(text=name+'  ',color='gold'),dict(text=desc,color='white')]) for name,desc in modes]+[
           dict(type='minecraft:plain_message',width=300,contents='均为单局玩法，不计番分。选定后返回桌面，点「开局」或「再来」。')],
        actions=[dict(label=dict(text=('✓ ' if i==current else '')+name,color='green' if i==current else 'white'),
             width=124,action=dict(type='minecraft:run_command',command=f'/trigger mj set {21+i}')) for i,(name,_) in enumerate(modes)],
        exit_action=dict(label='返回牌桌')))
fn('settings','execute unless entity @s[tag=jade.player,scores={jade.seat=0}] run return run '+tell('@s','只有东家可以设置玩法。'),
   cond('phase:1..2','return run '+tell('@s','本局正在进行，结算后可更改玩法。')),
   *[cond(f'key:20 mode:{i}','return run dialog show @s '+rules_menu(i)) for i in range(4)],
   call('choose'))
fn('choose',cond('phase:1..2','return 0'),*[cond(f'key:{21+i}',call(f'mode/{i}')) for i in range(4)])
for i,(name,desc) in enumerate(modes):
    fn(f'mode/{i}',*mode_set(i),tell(near,f'下一局 · {name}｜{desc}'),
       'tellraw @s '+js([button('开局',3),button('玩法设置',20,'aqua')]))
fn('load','scoreboard objectives add jade dummy','scoreboard objectives add mj trigger',
   'scoreboard objectives add jade.seat dummy','scoreboard objectives add jade.id dummy',
   add('active',0),add('id',0),add('mode',0),setv('four',4),setv('three',3),setv('twenty',20),
   data('names',js(tiles)),data('winds',js(list(winds))),data('icons',js(icons)),
   cond('active:1 phase:1..2',f'execute in minecraft:overworld at {center} run function jade:refresh'))
restore='execute as @a[tag=jade.large] run function jade:restore'
fn('restore','attribute @s minecraft:scale modifier remove jade:table',
   'attribute @s minecraft:entity_interaction_range modifier remove jade:reach',
   'tag @s remove jade.large')
fn('tick',
   'execute as @a[tag=jade.player] unless score @s jade.id = #id jade run tag @s remove jade.player',
   restore,
   'execute as @a[scores={mj=1..}] at @s run function jade:input',
   'scoreboard players set @a[scores={mj=..-1}] mj 0',
   'scoreboard players enable @a mj',
   cond('active:1',f'execute in minecraft:overworld at {center} run function jade:loop'))
fn('input','scoreboard players operation #key jade = @s mj','scoreboard players set @s mj 0',
   cond('key:1','return run function jade:create'),
   f'execute unless entity {center[:-1]},distance=..12] run return run '+tell('@s','请靠近主世界的麻将桌，或用 /trigger mj set 1 摆桌。'),
   f'execute at {center} run function jade:route')
fn('route',cond('key:2','return run function jade:join'),
   cond('key:20..24','return run function jade:settings'),
   cond('key:14 phase:1..','return run function jade:view'),
   'execute unless entity @s[tag=jade.player] run return run '+tell('@s','右键空椅加入牌局。'),
   *[f'execute if score @s jade.seat matches {s} run function jade:s{s}/key' for s in S])
def scaled(v):return round(v*.70,6)
fn('create',cond('active:1','return run '+tell('@s','已有一桌麻将。请等桌主收桌，或等全员离开 30 秒。')),
   'execute unless dimension minecraft:overworld run return run '+tell('@s','请在主世界摆桌。'),
   f'execute positioned ~ ~ ~-{scaled(3.36)} run function jade:place')
def loc(x,y,z):return ' '.join('^'+v if isinstance(v,str) else f'^{scaled(v):.6f}' for v in (x,y,z))
def rot(s,cmd):return f'execute rotated {-90*s} 0 run '+cmd
def transform(x,y,z):
    return 'transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[%sf,%sf,%sf]}'%tuple(map(scaled,(x,y,z)))
def item(s,xyz,model,scale,tags='',flat=False,extra='',pitch=0):
    return 'summon item_display '+loc(*xyz)+' {Tags:["jade.all"'+tags+'],'+extra+'Rotation:[%sf,%sf],item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"jade_mahjong:%s"}},%s}'%(-90*s,-90 if flat else pitch,model,transform(*scale))
def label(s,x,y,z,text,tag='',size=.8,flat=True):
    return 'summon text_display '+loc(x,y,z)+' {Tags:["jade.all"'+tag+'],Rotation:[%sf,%sf],text:{text:"%s",color:"yellow"},background:-1273228507,%s}'%(-90*s,-90 if flat else 0,text,transform(size,size,size))
def hit(s,x,y,z,key,w,h,tag=''):
    return f'summon interaction {loc(x,y,z)} {{Tags:["jade.all","jade.hit","jade.s{s}","jade.k{key}"{tag}],width:{scaled(w)}f,height:{scaled(h)}f,response:1b}}'
def rail(s,x,text,key,tag=''):
    return [label(s,x,1.04,2.34,text,tag,.72),hit(s,x,1.025,2.23,key,.32,.14,tag)]
place=[setv('active',1),add('id',1),setv('phase',0),setv('away',0),*mode_set(0),
       'summon marker ~ ~ ~ {Tags:["jade.all","jade.center"]}',
       rot(0,item(0,(0,.5,0),'table',(2.42424,)*3))]
# Keep only the chunks that were not already forced by the world owner.
for i,(x,z) in enumerate([(-4,-4),(-4,4),(4,-4),(4,4)]):
    place+= [f'execute store success score #force{i} jade run forceload add ~{x} ~{z}']
close=[tell(near,'翠玉麻将 · 已收桌。'),restore,'tag @a remove jade.player',add('id',1),setv('active',0),
       'kill @e[tag=jade.all,distance=..6]']
for i,(x,z) in enumerate([(-4,-4),(-4,4),(4,-4),(4,4)]):
    close+=[cond(f'force{i}:1',f'forceload remove ~{x} ~{z}')]
fn('close',*close)
fn('cleanup',f'execute in minecraft:overworld at {center} run function jade:close')
for s in S:
    setup=[item(s,(0,.75+lift,3.36),'chair',(1,)*3),
           hit(s,0,0,3.36,2,.87,.64+lift),
           label(s,0,.72,2.42,winds[s]+'家 · 右键坐垫入座',',"jade.sign"',.75,False),
           *rail(s,1.76,'收桌' if not s else '离座',4),*rail(s,-1.76,'牌河',5)]
    if s==0:setup+=rail(s,0,'开局',3,',"jade.start"')+rail(s,.72,'设置',20,',"jade.start"')
    fn(f's{s}/setup',*setup)
    place+=[setv(f'used{s}',0),rot(s,call(f's{s}/setup'))]
    fn(f's{s}/join',
       'execute if entity @s[tag=jade.player] run return run function jade:join',
       cond(f'!phase:0','return run '+tell('@s','已开局，暂时无法加入。')),
       cond(f'used{s}:1','return run '+tell('@s','该座位已有人。')),
       setv(f'used{s}',1),'tag @s add jade.player','scoreboard players operation @s jade.id = #id jade',
       f'scoreboard players set @s jade.seat {s}',tell('@s',f'你是{winds[s]}家。Shift 起身，右键椅子坐回。按 T 点击聊天栏选项。'),
       call(f's{s}/sit'),'tellraw @s '+js([dict(text='当前玩法：',color='gold'),dict(nbt='mode',storage='jade:g',color='aqua')]))
    yaw=180-90*s
    fn(f's{s}/sit','ride @s dismount',rot(s,f'tp @s {loc(0,.65+lift,3.36)} {yaw} 32'),
        f'ride @s mount @e[type=interaction,tag=jade.s{s},tag=jade.k2,distance=..4,limit=1]')
    fn(f's{s}/seat_check',
       f'execute rotated {-90*s} 0 positioned {loc(0,.6+lift,3.36)} unless entity @s[distance=..{scaled(1.05)}] at {center} run function jade:s{s}/reseat')
    fn(f's{s}/reseat','ride @s dismount',rot(s,f'tp @s {loc(0,.65+lift,3.36)}'),
       f'ride @s mount @e[type=interaction,tag=jade.s{s},tag=jade.k2,distance=..4,limit=1]')
    fn(f's{s}/leave',*(['function jade:close'] if s==0 else [
        call('restore'),'ride @s dismount','tag @s remove jade.player',setv(f'used{s}',0),tell('@s','已离座。')]))
fn('place',*place,call('s0/join'),'tellraw @s '+js([button('玩法设置',20,'aqua'),button('开局 · 空位补电脑',3),button('收桌',4,'red')]))
fn('join',*[f'execute if entity @s[tag=jade.player,scores={{jade.seat={s}}}] run return run function jade:s{s}/sit' for s in S],
   *[cond(f'used{s}:0','return run '+call(f's{s}/join')) for s in S],tell('@s','座位已满。'))
keys=[2,3,4,5,6,7,8,9,10,11,12,13,14,20,*range(100,114),*range(200,234)]
fn('click',setv('key',0),*[f'execute if entity @s[tag=jade.k{k}] run {setv("key",k)}' for k in keys],
   *[f'execute if entity @s[tag=jade.s{s}] on target if entity @s[type=player,distance=..12] run function jade:s{s}/click' for s in S],
   'data remove entity @s interaction')
fn('loop','execute as @e[type=interaction,tag=jade.hit,distance=..5] if data entity @s interaction run function jade:click',
   cond('active:0','return 0'),
   f'execute if entity {near} run '+setv('away',0),add('away',1),
   cond('away:601..','return run function jade:close'),
   cond('phase:1..2',call('seated')),cond('phase:1..2',call('step')))
fn('seated',
   *[f'execute as {player(s)} run function jade:s{s}/seat_check' for s in S])
for s in S:
    fn(f's{s}/click',cond('key:2','return run '+call(f's{s}/join')),
       cond('key:20','return run function jade:settings'),
       cond('key:14 phase:1..','return run function jade:view'),
       f'execute if entity @s[tag=jade.player,scores={{jade.seat={s}}}] run function jade:s{s}/key')
    fn(f's{s}/key',cond('key:4','return run '+call(f's{s}/leave')),
       cond('key:5 phase:1..','return run '+call('history')),
       cond('key:15 phase:1..2','return run '+call(f's{s}/advice')),
       cond('key:3 !phase:1..2','return run '+call('start')) if not s else '',
       cond(f'phase:1 turn:{s}',call(f's{s}/play')),
       cond(f'phase:2 pending{s}:1',call(f's{s}/reply')))

# A suit can be consumed from left to right: three identical sequences
# can always be replaced by three triplets. Only the remainder needs runs.
fn('win',setv('win',0),setv('pairs',0),
   *[cond(f'c{i}:2',add('pairs',1)) for i in T],
   cond('pairs:7','return run '+setv('win',1)),
   *[cond(f'win:0 c{i}:2..',call(f'pair/{i}')) for i in T])
for i in T:
    fn(f'pair/{i}',add(f'c{i}',-2),call('groups'),add(f'c{i}',2))
groups=[op(f'g{i}',f'c{i}') for i in T]
for i in T:
    groups+=[cond(f'g{i}:3..',add(f'g{i}',-3))]
    if i<27 and i%9<7:
        for j in [i+1,i+2]:
            groups += [op(f'g{j}',f'g{i}','-='),cond(f'g{j}:..-1','return 0')]
    else: groups+=[cond(f'!g{i}:0','return 0')]
fn('groups',*groups,setv('win',1))

# Advice works on scratch counts. It never changes legal actions or the wall.
starts=[i for i in range(27) if i%9<7]
for s in S:
    p=f's{s}/'
    fn(p+'choose_suit',*[cmd for suit in range(3) for cmd in [
       setv(f'sum{suit}',0),*[op(f'sum{suit}',f'h{s}_{i}','+=') for i in range(suit*9,suit*9+9)]]],
       op('minimum','sum0'),op('minimum','sum1','<'),op('minimum','sum2','<'),
       *[f'execute if score #sum{i} jade = #minimum jade run '+setv(f'lack{s}',i) for i in (2,1,0)],
       *[cond(f'lack{s}:{i}',data(f'suit{s}',js(' · 缺'+suit))) for i,suit in enumerate('万筒索')],
       'tellraw '+player(s)+' '+js([dict(text='自动定缺',color='gold'),dict(nbt=f'suit{s}',storage='jade:g'),dict(text='，请先打完缺门牌。')]))
    fn(p+'count_lack',setv(f'must{s}',0),*[cond(f'lack{s}:{i//9} h{s}_{i}:1..',setv(f'must{s}',1)) for i in range(27)])
    fn(p+'check_pick',setv('blocked',0),*[cond(f'mode:2 must{s}:1 pick:{9*i}..{9*i+8} !lack{s}:{i}',setv('blocked',1)) for i in range(3)])
    fn(p+'init_hints',setv(f'temp{s}',0),setv(f'fur{s}',0),setv(f'called{s}',0),
       setv(f'lack{s}',-1),setv(f'must{s}',0),data(f'suit{s}','""'),
       setv(f'kan{s}',0),setv(f'ankan{s}',0),setv(f'afterkan{s}',0),
       setv(f'initial{s}',int(s!=0)),data(f'hint{s}','""'),data(f'wait{s}','[]'),
       *[setv(f'{key}{s}_{i}',0) for i in T for key in ('out','usedtile','pon','chi')])
    fn(p+'advice',cond(f'phase:1 turn:{s} self:1','return run '+call(p+'tsumo_hint')),
       cond(f'phase:1 turn:{s} sel:-1','return run '+tell('@s','先选一张手牌，就能预览打出后的听牌。')),
       cond(f'phase:1 turn:{s}','return run '+call(p+'preview')),
       call(p+'waits'),call(p+'report'))
    fn(p+'preview',call(p+'copy'),store('args.choice','pick'),macro(p+'try_drop'),call(p+'report'))
    fn(p+'try_drop','$scoreboard players remove #c$(choice) jade 1',
       f'$scoreboard players add #out{s}_$(choice) jade 1',call(p+'scan'),
       f'$scoreboard players remove #out{s}_$(choice) jade 1')
    fn(p+'waits',call(p+'copy'),call(p+'scan'))
    fn(p+'clear_hint',data(f'hint{s}','""'),data(f'wait{s}','[]'),setv(f'fur{s}',0))
    # A possible completion must fit into a pair, triplet, or sequence.
    scan=[]
    for i in T:
        candidates=[f'c{i}:1..']
        for a in starts:
            if a<=i<=a+2:
                candidates.append(' '.join(f'c{b}:1..' for b in range(a,a+3) if b!=i))
        scan += [setv('possible',0),*[cond(test,setv('possible',1)) for test in candidates],
                 cond('possible:1',call(p+f'candidate/{i}'))]
        fn(p+f'candidate/{i}',op('owned',f'c{i}'),op('owned',f'usedtile{s}_{i}','+='),
           cond(f'mode:2 lack{s}:{i//9}','return 0') if i<27 else cond('mode:2','return 0'),
           cond('owned:4..','return 0'),add(f'c{i}',1),call('win'),add(f'c{i}',-1),
           cond('win:0','return 0'),add('ready',1),
           f'data modify storage jade:g wait{s} append from storage jade:g names[{i}]',
           cond(f'mode:0..1 out{s}_{i}:1..',setv(f'fur{s}',1)))
    fn(p+'scan',call(p+'clear_hint'),setv('ready',0),
       *[cond(f'mode:2 lack{s}:{i//9} c{i}:1..','return 0') for i in range(27)],
       *scan,cond('ready:0','return 0'),
       data(f'hint{s}','"  听 "'),cond(f'temp{s}:1',data(f'hint{s}','"  同巡振听 "')),
       cond(f'fur{s}:1',data(f'hint{s}','"  舍牌振听 "')))
    fn(p+'report',cond('ready:0','return run '+tell(player(s),'未听牌','gray')),
       'tellraw '+player(s)+' '+js([dict(text='听牌  ',color='green'),dict(nbt=f'wait{s}[]',storage='jade:g',separator={'text':' · '},color='yellow')]),
       cond(f'fur{s}:1',tell(player(s),'舍牌振听：听牌中有自己打过的牌，日麻中只能自摸。','red')),
       cond(f'temp{s}:1 fur{s}:0',tell(player(s),'同巡振听：放过了胡牌机会，下次摸牌后解除。','red')))
    fn(p+'passed',cond('mode:2..','return 0'),setv(f'temp{s}',1),
       cond(f'fur{s}:0',data(f'hint{s}','"  同巡振听 "')),
       cond('mode:0',tell(player(s),'同巡振听 · 已过胡，持续到下次摸牌。本局仅作提示。','red')),
       cond('mode:1',tell(player(s),'同巡振听 · 下次摸牌前不能荣和。','red')))

# Standard Japanese yaku that can occur under the pack's four-meld rules.
# Try every pair and both ways of using the lowest remaining tile.
for s in S:
    p=f's{s}/'
    fn(p+'tsumo_hint',cond('mode:2..','return run '+tell(player(s),'可以自摸！','green')),call(p+'copy'),setv('ron',0),call(p+'judge'))
    fn(p+'ron_hint',cond('mode:2..','return run '+tell(player(s),'可以胡牌！','green')),setv('ron',1),call(p+'judge'),
       cond('mode:1','return 0'),
       cond(f'fur{s}:1',tell(player(s),'舍牌振听 · 日麻不能荣和，本局仍可胡。','red')),
       cond(f'temp{s}:1 fur{s}:0',tell(player(s),'同巡振听 · 日麻不能荣和，本局仍可胡。','red')))
    fn(p+'judge',op('called',f'called{s}'),op('kans',f'kan{s}'),op('concealed',f'ankan{s}'),
       op('rinshan',f'afterkan{s}'),setv('seat',s),
       *[op(f'{k}{i}',f'{k}{s}_{i}') for i in T for k in ('pon','chi','usedtile')],
       call('yaku/check'),
       cond('mode:0 yaku:0',tell(player(s),'无役 · 按日麻规则不能胡，本局仍可胡。','red')),
       cond('mode:1 yaku:0',tell(player(s),'无役 · 本局不能胡。','red')),
       cond('yaku:1 ron:0',tell(player(s),'可以自摸！','green')),
       cond(f'yaku:1 ron:1 fur{s}:0 temp{s}:0',tell(player(s),'有役 · 可以荣和！','green')))
    fn(p+'strict_ron',call(p+'waits'),store('args.t','last'),macro(p+'extra'),call(p+'ron_hint'),
       cond('yaku:0',setv(f'ok{s}_7',0)),
       cond(f'fur{s}:1',tell(player(s),'舍牌振听 · 本局不能荣和。','red')),
       cond(f'temp{s}:1',tell(player(s),'同巡振听 · 本局不能荣和。','red')),
       cond(f'fur{s}:1',setv(f'ok{s}_7',0)),cond(f'temp{s}:1',setv(f'ok{s}_7',0)))
found='return run '+setv('yaku',1)
check=[setv('yaku',0),cond('called:0 ron:0',found),cond('ron:0 rinshan:1',found),
       cond('left:0',found),cond('kans:3..',found),setv('pairs',0),setv('terminal',0)]
for a in range(3):check+=[setv(f'suit{a}',0)]
for i in T:
    check += [op(f'g{i}',f'c{i}'),cond(f'c{i}:2',add('pairs',1)),
              op('total',f'c{i}'),op('total',f'usedtile{i}','+=')]
    if i<27:check += [cond('total:1..',setv(f'suit{i//9}',1))]
    if i>=27 or i%9 in (0,8):check += [cond('total:1..',setv('terminal',1))]
    if i>=27:
        check += [cond('total:3..'+('' if i==27 or i>=31 else f' seat:{i-27}'),found)]
fn('yaku/check',*check,cond('pairs:7',found),cond('terminal:0',found),
   op('suits','suit0'),op('suits','suit1','+='),op('suits','suit2','+='),cond('suits:..1',found),
   *[cond(f'yaku:0 g{i}:2..',call(f'yaku/pair/{i}')) for i in T])
for i in T:
    fn(f'yaku/pair/{i}',setv('eyes',i),add(f'g{i}',-2),call('yaku/split'),add(f'g{i}',2))
    fn(f'yaku/take/{i}',cond(f'g{i}:3..',call(f'yaku/trip/{i}')),
       cond(f'yaku:0 g{i+1}:1.. g{i+2}:1..',call(f'yaku/run/{i}')) if i in starts else '')
    fn(f'yaku/trip/{i}',add(f'g{i}',-3),add(f'pon{i}',1),add('concealed',1),
       call('yaku/split'),add('concealed',-1),add(f'pon{i}',-1),add(f'g{i}',3))
    if i in starts:
        fn(f'yaku/run/{i}',*[add(f'g{x}',-1) for x in range(i,i+3)],add(f'chi{i}',1),
           call('yaku/split'),add(f'chi{i}',-1),*[add(f'g{x}',1) for x in range(i,i+3)])
fn('yaku/split',*[cond(f'g{i}:1..','return run '+call(f'yaku/take/{i}')) for i in T],call('yaku/matches'))
matches=[setv('runs',0),setv('outside',1),setv('two_sided',0),op('hidden','concealed')]
for i in starts:
    matches += [cond(f'called:0 chi{i}:2..',found),op('runs',f'chi{i}','+=')]
    if i%9 not in (0,6):matches += [cond(f'chi{i}:1..',setv('outside',0))]
    if i%9!=6:matches += [cond(f'chi{i}:1.. last:{i}',setv('two_sided',1))]
    if i%9!=0:matches += [cond(f'chi{i}:1.. last:{i+2}',setv('two_sided',1))]
for i in T:
    if i<27 and i%9 not in (0,8):
        matches += [cond(f'pon{i}:1..',setv('outside',0)),cond(f'eyes:{i}',setv('outside',0))]
    matches += [cond(f'ron:1 last:{i} c{i}:3 pon{i}:1..',add('hidden',-1))]
fn('yaku/matches',*matches,cond('runs:0',found),cond('outside:1',found),cond('hidden:3..',found),
   *[cond(f'chi{i}:1.. chi{i+3}:1.. chi{i+6}:1..',found) for i in (0,9,18)],
   *[cond(f'chi{i}:1.. chi{i+9}:1.. chi{i+18}:1..',found) for i in range(7)],
   *[cond(f'pon{i}:1.. pon{i+9}:1.. pon{i+18}:1..',found) for i in range(9)],
   *[cond(f'called:0 runs:4 two_sided:1 !eyes:27 !eyes:{27+s} !eyes:31.. seat:{s}',found) for s in S])
fn('pop','execute store result score #index jade run random value 0..135',
   'execute if score #index jade >= #left jade run function jade:reroll',
   store('args.i','index'),macro('remove'),add('left',-1))
fn('reroll',op('max','left'),add('max',-1),store('args.max','max'),macro('random'))
fn('random','$execute store result score #index jade run random value 0..$(max)')
fn('remove','$execute store result score #tile jade run data get storage jade:g wall[$(i)]',
   '$data remove storage jade:g wall[$(i)]')
start=[setv('phase',1),'kill @e[tag=jade.start,distance=..5]','kill @e[tag=jade.round,distance=..5]','kill @e[tag=jade.sign,distance=..5]',
        data('wall',js(list(T)*4)),setv('left',136),setv('turn',0),setv('last',-1),
        cond('mode:2',data('wall',js(list(range(27))*4))),cond('mode:2',setv('left',108)),
        data('news','"东家起牌"'),*[cond(f'mode:{i}',tell(near,f'{name} · {desc}')) for i,(name,desc) in enumerate(modes)]]
roundtag=',"jade.round"'
for s in S:
    start += [call(f's{s}/init_hints'),setv(f'river{s}',0),data(f'melds{s}','[]'),data(f'river{s}','[]'),data(f'faces{s}','[]'),setv(f'bot{s}',-1),
              *[setv(f'h{s}_{i}',0) for i in T],*[setv(f'p{s}_{i}',0) for i in T],
              *[call(f's{s}/take') for _ in range(13)],
              cond('mode:2',call(f's{s}/choose_suit')),cond('mode:2',call(f's{s}/count_lack'))]
    if s:start += [call(f's{s}/render')]
    fn(f's{s}/take',call('pop'),store('args.t','tile'),macro(f's{s}/receive'))
    fn(f's{s}/receive',f'$scoreboard players add #h{s}_$(t) jade 1')
    fn(f's{s}/draw',cond('left:0','return run function jade:empty'),setv('drew',1),setv(f'temp{s}',0),call(f's{s}/take'),call(f's{s}/turn'))
    fn(f's{s}/copy',*[op(f'c{i}',f'h{s}_{i}') for i in T])
    # Render sorted tiles and retain the mapping from click region to tile.
    rt=roundtag+f',"jade.hand{s}"'
    render=[f'kill @e[tag=jade.hand{s},distance=..5]',setv('slot',0),data(f'text{s}','[]')]
    for i in T:
        render += [cond(f'h{s}_{i}:1..',f'function jade:s{s}/copies {{t:{i}}}')]
    fn(f's{s}/render',rot(s,call(f's{s}/row')))
    fn(f's{s}/row',*render)
    fn(f's{s}/copies','$'+data('args.t','$(t)'),
       *[f'$execute if score #h{s}_$(t) jade matches {n}.. run function jade:s{s}/one' for n in range(1,5)])
    fn(f's{s}/one',store('args.n','slot'),macro(f's{s}/slot'),add('slot',1))
    fn(f's{s}/slot',f'$scoreboard players set #slot{s}_$(n) jade $(t)',
       f'$data modify storage jade:g text{s} append from storage jade:g names[$(t)]',
       f'$function jade:s{s}/slot/$(n) {{t:$(t)}}')
    for n in range(14):
        x=(n-6.5)*.222
        def piece(t):return item(s,(x,1.2,1.82),'tile_'+t,(.308,.386,.35),rt+f',"jade.tile{s}_{n}"')
        fn(f's{s}/slot/{n}','$'+piece('$(t)'),
           hit(s,x,1.006,1.82,100+n,.218,.44,rt))
fn('refresh',*[call(f's{s}/render') for s in (1,2,3,0)],
   *[cond(f'turn:{s}',f'execute store result score #slot jade run data get storage jade:g text{s}') for s in S],
   setv('sel',-1),'kill @e[tag=jade.controls,distance=..5]',
   *[cond(f'phase:1 turn:{s}',call(f's{s}/turn')) for s in S])
fn('start',*start,call('s0/draw'))
fn('empty',data('news','"流局"'),call('finish'))
fn('finish',setv('phase',3),restore,'kill @e[tag=jade.controls,distance=..5]',
   'kill @e[tag=jade.preview,distance=..5]',
   *[call(f's{s}/render') for s in S],
   'title @a[distance=..12] actionbar {"text":"本局结束 · 公开手牌","color":"gold"}',
   'tellraw '+near+' '+js([{'text':'翠玉麻将 · ','color':'gold'},{'nbt':'news','storage':'jade:g','color':'yellow'}]),
   'tellraw '+player(0)+' '+js([button('玩法设置',20,'aqua'),button('再来',3),button('收桌',4,'red')]),
   *[rot(0,c) for c in rail(0,0,'再来',3,',"jade.start"')+rail(0,.72,'设置',20,',"jade.start"')])
def message(content):return dict(type='minecraft:plain_message',width=280,contents=content)
history=[data('page.body','[]')]
for s in S:
    history+=[f'data modify storage jade:g page.body append value '+js(message(dict(text=winds[s]+'家',color='gold'))),
              cond(f'river{s}:0','data modify storage jade:g page.body append value '+js(message({'text':'暂无弃牌','color':'gray'})))]
    for row in range(3):
        lines=[data('line.row','""')]
        for i in range(row*14,min(40,row*14+14)):
            lines += [cond(f'river{s}:{i+1}..',f'data modify storage jade:g line.icon set from storage jade:g faces{s}[{i}]'),
                      cond(f'river{s}:{i+1}..',macro('append_icon','line'))]
        lines+=[macro('add_row','line')]
        fn(f's{s}/history{row}',*lines)
        history+=[cond(f'river{s}:{row*14+1}..',call(f's{s}/history{row}'))]
fn('append_icon','$'+data('line.row','"$(row)$(icon)"'))
fn('add_row','$data modify storage jade:g page.body append value '+js(message([{'text':'\n'},dict(text='$(row)',font='jade_mahjong:river',shadow_color=0),{'text':'\n\n'}])))
fn('show_river','$dialog show @s {type:"minecraft:notice",title:"牌河 · 按出牌顺序查看（对局继续）",pause:false,body:$(body),action:{label:"返回牌桌"}}','return 1')
fn('history',*history,macro('show_river','page'))
for s in S:
    for b in (0,1):
        fn(f's{s}/sign{b}',setv(f'bot{s}',b),f'kill @e[tag=jade.sign{s},distance=..5]',
           rot(s,label(s,0,.72,2.42,winds[s]+'家 · '+('电脑' if b else '玩家'),roundtag+f',"jade.sign{s}"',.78,False)))
fn('step',add('timer',1),
   *[f'execute if score #initial{s} jade matches 1 if score #timer jade matches {s+1} if entity {player(s)} run function jade:s{s}/initial' for s in S],
   *[f'execute unless score #bot{s} jade matches {b} {"unless" if b else "if"} entity {player(s)} run function jade:s{s}/sign{b}' for s in S for b in (0,1)],
   *[cond(f'phase:1 turn:{s}','return run '+call(f's{s}/tick')) for s in S],
   cond('phase:2',call('waiting')))
def nbt(key,**styles):return dict(nbt=key,storage='jade:g',**styles)
def inspect(s):return 'tellraw @s '+js([dict(text=winds[s]+'家  ',color='gold'),nbt(f'text{s}[]',separator={'text':'  '},color='white')])
guard='execute if score @s jade.id = #id jade run return 0'
fn('view',cond('phase:3','return run function jade:all'),
   *[f'execute if entity @s[tag=jade.player,scores={{jade.seat={s}}}] run return run function jade:s{s}/private' for s in S],
   guard,'execute unless entity @s[tag=jade.player] run function jade:all')
fn('all',*[inspect(s) for s in S])
hud=[op('seconds','limit'),op('seconds','timer','-='),add('seconds',19),op('seconds','twenty','/=')]
for s in S:
    bar=[nbt('mode',color='green'),dict(text='  '+winds[s]+'家',color='gold'),nbt(f'suit{s}',color='red'),dict(text='  '),nbt('news',color='yellow'),
         dict(text='  '),nbt('status',color='white'),dict(score=dict(name='#seconds',objective='jade'),color='gold'),
         dict(text='s  余'),dict(score=dict(name='#left',objective='jade')),
         nbt(f'hint{s}',color='gold'),nbt(f'wait{s}[]',separator={'text':' '},color='aqua')]
    hud+=[f'title {player(s)} actionbar '+js(bar)]
    options=[dict(text=winds[s]+'家  ',color='gold')]
    for n in range(14):
        options.extend([nbt(f'text{s}[{n}]',color='aqua' if n%2 else 'white',click_event=dict(action='run_command',command=f'/trigger mj set {100+n}')),dict(text=' ')])
    options.append(button('出牌',6,'yellow'))
    fn(f's{s}/menu','tellraw @s '+js(options))
    fn(f's{s}/private',cond(f'phase:1 turn:{s}',call(f's{s}/menu')),
       cond(f'phase:1 !turn:{s}',inspect(s)),cond('phase:2',inspect(s)),
       cond(f'phase:2 pending{s}:1',call(f's{s}/remind')),
       cond(f'phase:1 turn:{s} self:1','tellraw @s '+js([button('自摸',7)])),
       *[cond(f'phase:1 turn:{s} can{i}:1..','tellraw @s '+js([button('杠'+tiles[i],200+i)])) for i in T])
fn('hud',*hud)
def controls(s,x,labeltext,key):
    return [rot(s,c) for c in rail(s,x,labeltext,key,roundtag+',"jade.controls"')]
def chat(s,text,key):return 'tellraw '+player(s)+' '+js([button(text,key,'yellow')])
def offer(s,x,text,key):
    return [*controls(s,x,text,key),chat(s,text,key)]
def save_meld(s,group):
    return f'data modify storage jade:g melds{s} append value '+js(dict(zip('abcd',group)))
for s in S:
    path=f's{s}/'
    fn(path+'initial',setv(f'initial{s}',0),call(path+'waits'),cond('ready:1..',call(path+'report')))
    turn=[setv('phase',1),setv('timer',0),setv('limit',1200),setv('sel',-1),
          setv(f'initial{s}',0),call(path+'clear_hint'),
          data('status',js(winds[s]+'家出牌')),'kill @e[tag=jade.controls,distance=..5]',
          call(path+'render'),call(path+'copy'),call('win'),op('self','win'),
          cond('drew:0',setv('self',0)),
          setv('kong',-1),setv('num',0),*controls(s,-1.19,'出牌',6),
          cond('mode:2',call(path+'count_lack')),cond(f'mode:2 must{s}:1',setv('self',0)),
          cond('mode:1 self:1',call(path+'tsumo_hint')),cond('mode:1 self:1 yaku:0',setv('self',0)),
          f'execute unless score #mode jade matches 1 if score #self jade matches 1 if entity {player(s)} run '+call(path+'tsumo_hint'),
          *[cond('self:1',x) for x in offer(s,-.74,'自摸',7)]]
    for i in T:
        turn += [setv(f'can{i}',0),
                 cond(f'left:1.. h{s}_{i}:4',setv(f'can{i}',4)),
                 cond(f'left:1.. h{s}_{i}:1 p{s}_{i}:1',setv(f'can{i}',1)),
                 cond(f'mode:2 must{s}:1',setv(f'can{i}',0)),
                 cond(f'can{i}:1..',call(path+f'offer/{i}'))]
        fn(path+f'offer/{i}',setv('kong',i),
           *[cond(f'num:{n}',c) for n in range(4) for c in controls(s,-.12+n*.49,'杠'+tiles[i],200+i)],
           chat(s,'杠'+tiles[i],200+i),add('num',1))
    fn(path+'turn',*turn,call('hud'),
       f'execute as {player(s)} at @s run playsound minecraft:block.note_block.pling master @s ~ ~ ~ 0.5 1.4')
    fn(path+'tick',call('hud'),cond('timer:1200..','return run '+call(path+'auto')),
       f'execute if score #timer jade matches 27.. unless entity {player(s)} run '+call(path+'auto'))
    auto=[cond('self:1','return run '+call(path+'self')),
          cond('kong:0..','return run '+call(path+'kong')),setv('low',100)]
    for i in T:
        auto += [cond(f'h{s}_{i}:1..',call(path+f'value/{i}'))]
        fn(path+f'value/{i}',cond(f'mode:2 must{s}:1 !lack{s}:{i//9}','return 0'),
           op('value',f'h{s}_{i}'),setv('six',6),op('value','six','*='),
           *[cond(f'h{s}_{j}:1..',add('value',3-abs(i-j))) for j in T if i<27 and i//9==j//9 and abs(i-j)<=2],
           'execute if score #value jade < #low jade run '+setv('pick',i),op('low','value','<'))
    fn(path+'auto',*auto,call(path+'discard'))
    fn(path+'self',data('news',js(winds[s]+'家自摸')),call('finish'))
    fn(path+'play',cond('key:6 sel:0..','return run '+call(path+'discard')),
       cond('key:7 self:1','return run '+call(path+'self')),
       *[cond(f'key:{200+i} can{i}:1..','return run '+call(path+f'kong/{i}')) for i in T],
       *[cond(f'key:{100+n} slot:{n+1}..','return run '+call(path+f'select/{n}')) for n in range(14)])
    fn(path+'lower',*[cond(f'sel:{n}',f'execute as @e[tag=jade.tile{s}_{n},distance=..5] at @s run tp @s ~ ~-{scaled(.12)} ~') for n in range(14)])
    for n in range(14):
        fn(path+f'select/{n}',call(path+'lower'),call(path+'clear_hint'),cond(f'sel:{n}','return run '+setv('sel',-1)),
            setv('sel',n),op('pick',f'slot{s}_{n}'),
            call(path+'check_pick'),cond('blocked:1',setv('sel',-1)),cond('blocked:1','return run '+tell('@s','定缺 · 请先打完缺门牌。','red')),
           'tellraw @s '+js([dict(text='已选：',color='gold'),nbt(f'text{s}[{n}]',color='white'),button('出牌',6)]),
           f'execute as @e[tag=jade.tile{s}_{n},distance=..5] at @s run tp @s ~ ~{scaled(.12)} ~',
           call(path+'preview'))
    fn(path+'kong',*[cond(f'kong:{i}','return run '+call(path+f'kong/{i}')) for i in T])
    # Store complete groups. Lay them out from the right edge, in table coordinates.
    for i in T:
        fn(path+f'kong/{i}',setv(f'h{s}_{i}',0),setv(f'p{s}_{i}',0),data('news',js(winds[s]+'家杠 '+tiles[i])),
           setv(f'usedtile{s}_{i}',4),setv(f'pon{s}_{i}',1),add(f'kan{s}',1),setv(f'afterkan{s}',1),
           cond(f'can{i}:4',add(f'ankan{s}',1)),
           cond(f'can{i}:1',f'data modify storage jade:g melds{s}[{{a:{i},b:{i},c:{i}}}].d set value {i}'),
           cond(f'can{i}:4',save_meld(s,[i]*4)),call(path+'melds'),
           call(path+'draw'))
    fn(path+'melds',f'execute at {center} rotated {-90*s} 0 run function jade:s{s}/arrange')
    arrange=[f'kill @e[tag=jade.meld{s},distance=..4]',setv('mx',round(scaled(1520))),setv('mn',0)]
    for g in range(4):
        for field in 'dcba':
            source=f'melds{s}[{g}].{field}'
            arrange+=[f'execute if data storage jade:g {source} run data modify storage jade:g piece.t set from storage jade:g {source}',
                      f'execute if data storage jade:g {source} run function jade:s{s}/flat']
        arrange+=[add('mx',-30)]
    fn(path+'arrange',*arrange)
    fn(path+'flat','execute store result storage jade:g piece.x double 0.001 run scoreboard players get #mx jade',
       store('piece.n','mn'),macro(path+'place_meld','piece'),add('mx',-106),add('mn',1))
    fn(path+'place_meld','$'+item(s,('$(x)',1.029,1.82),'tile_$(t)',(.208,.242,.12),
             roundtag+f',"jade.meld{s}","jade.meld{s}_$(n)"',True,'brightness:{sky:15,block:15},'))
    fn(path+'discard',op('last','pick'),store('args.t','last'),store('args.n',f'river{s}'),
       setv(f'afterkan{s}',0),rot(s,macro(path+'drop')),add(f'river{s}',1),call(path+'render'),cond('mode:2',call(path+'count_lack')),
       f'execute if entity {player(s)} run function jade:s{s}/waits',call(path+'wait'))
    fn(path+'drop',f'$scoreboard players remove #h{s}_$(t) jade 1',
       f'$scoreboard players add #out{s}_$(t) jade 1',
       'kill @e[tag=jade.preview,distance=..5]',
       '$'+item(0,(0,2.42,0),'tile_$(t)',(.61,.62,.28),roundtag+',"jade.preview"',extra='billboard:"center",brightness:{sky:15,block:15},'),
       f'$data modify storage jade:g faces{s} append from storage jade:g icons[$(t)]',
       f'$data modify storage jade:g river{s} append from storage jade:g names[$(t)]',
       f'$function jade:s{s}/river/$(n) {{t:$(t)}}',
       *[f'execute if score #last jade matches {i} run '+data('news',js(winds[s]+'家打 '+tiles[i])) for i in T])
    # Fit the four expanding rivers inside the standing hands.
    slots=[(r,c-r-1.5) for r in range(5) for c in range(4+2*r)]
    for n,(row,col) in enumerate(slots):
        fn(path+f'river/{n}',
           '$'+item(s,(col*.172,1.025,.465+.216*row),'tile_$(t)',(.232,.204,.10),roundtag+f',"jade.r{s}_{n}"',True,'brightness:{sky:15,block:15},'))

# Replies: 7 win, 8 kong, 9 pong, 10..12 runs, 13 pass.
for s in S:
    path=f's{s}/'
    others=[(s+i)%4 for i in (1,2,3)]
    fn(path+'wait',setv('phase',2),setv('timer',0),setv('limit',200),
        data('status','"应牌"'),'kill @e[tag=jade.controls,distance=..5]',
       setv(f'pending{s}',0),setv(f'resp{s}',13),
       *[call(f's{j}/options') for j in others],call('hud'))
    fn(path+'options',setv(f'pending{s}',0),setv(f'resp{s}',13),
       *[setv(f'ok{s}_{k}',0) for k in range(7,13)],call(path+'copy'),
       store('args.t','last'),macro(path+'extra'),call('win'),op(f'ok{s}_7','win'),
       cond('mode:3',setv(f'ok{s}_7',0)),
       cond(f'mode:2 must{s}:1','return run '+setv(f'ok{s}_7',0)),
       *[cond(f'mode:2 lack{s}:{i} last:{9*i}..{9*i+8}','return run '+setv(f'ok{s}_7',0)) for i in range(3)],
       cond(f'mode:1 ok{s}_7:1',call(path+'strict_ron')),
       f'execute unless score #mode jade matches 1 if score #ok{s}_7 jade matches 1 if entity {player(s)} run '+call(path+'ron_hint'),
       *[cond(f'last:{i}',call(path+f'check/{i}')) for i in T],
       *[cond(f'ok{s}_{k}:1',setv(f'pending{s}',1)) for k in range(7,13)],
       f'execute if score #pending{s} jade matches 1 if entity {player(s)} run '+call(path+'choices'))
    fn(path+'extra','$scoreboard players add #c$(t) jade 1')
    choices=offer(s,1.37,'过',13)
    for k,labeltext in [(7,'胡'),(8,'杠'),(9,'碰')]:
        choices += [cond(f'ok{s}_{k}:1',c) for c in offer(s,{7:-.49,8:0,9:.43}[k],labeltext,k)]
    for i in T:
        check=[cond(f'h{s}_{i}:3 left:1..',setv(f'ok{s}_8',1)),
               cond(f'h{s}_{i}:2..',setv(f'ok{s}_9',1))]
        for k in range(7,13):
            if k==7:
                fn(path+f'claim/{i}_{k}',add(f'h{s}_{i}',1),call(path+'render'),
                   data('news',js(winds[s]+'家胡 '+tiles[i]+' · 点炮')),call('finish'))
                continue
            if k>=10:
                first=i+k-12
                if i>=27 or first//9!=i//9 or first%9>6:continue
                group=list(range(first,first+3))
                labeltext='吃'+''.join(str(b%9+1) for b in group)
                check += [cond(' '.join(['!mode:2',f'turn:{(s-1)%4}']+[f'h{s}_{b}:1..' for b in group if b!=i]),setv(f'ok{s}_{k}',1))]
                choices += [cond(f'last:{i} ok{s}_{k}:1',c) for c in offer(s,(-1.41,-.95,.90)[k-10],labeltext,k)]
            else:
                group=[i]*(4 if k==8 else 3)
                labeltext='杠' if k==8 else '碰'
            fn(path+f'claim/{i}_{k}',add(f'h{s}_{i}',1),setv(f'p{s}_{i}',1) if k==9 else '',
                setv('drew',0),
               setv(f'called{s}',1),*[add(f'usedtile{s}_{b}',1) for b in group],
               add(f'chi{s}_{group[0]}',1) if k>=10 else setv(f'pon{s}_{i}',1),
               add(f'kan{s}',1) if k==8 else '',setv(f'afterkan{s}',int(k==8)),
               *[add(f'h{s}_{b}',-1) for b in group],
                save_meld(s,group),call(path+'melds'),
               data('news',js(winds[s]+'家'+labeltext+' '+tiles[i])),
               call(path+('draw' if k==8 else 'turn')))
        fn(path+f'check/{i}',*check)
    fn(path+'choices',*choices)
    fn(path+'remind',*[c for c in choices if 'tellraw ' in c])
    fn(path+'reply',cond('key:13','return run '+setv(f'pending{s}',0)),
       *[cond(f'key:{k} ok{s}_{k}:1',setv(f'resp{s}',k)) for k in range(7,13)],
       cond(f'!resp{s}:13',setv(f'pending{s}',0)))
    fn(path+'botreply',setv(f'pending{s}',0),
       *[cond(f'ok{s}_{k}:1','return run '+setv(f'resp{s}',k)) for k in (7,8,9)])
    fn(path+'resolve',
       *[cond(f'ok{j}_7:1 !resp{j}:7',call(f's{j}/passed')) for j in others],
       *[cond(f'resp{j}:{r}','return run '+call(f's{j}/claim')) for r in ('7','8..9','10..12') for j in others],
       setv('turn',others[0]),call(f's{others[0]}/draw'))
    fn(path+'undo',add(f'river{s}',-1),f'data remove storage jade:g river{s}[-1]',f'data remove storage jade:g faces{s}[-1]',
       'kill @e[tag=jade.preview,distance=..5]',
       store('args.n',f'river{s}'),macro(path+'erase'))
    fn(path+'erase',f'$kill @e[tag=jade.r{s}_$(n),distance=..5]')
    fn(path+'claim',*[cond(f'turn:{j}',call(f's{j}/undo')) for j in others],
       setv('turn',s),store('args.t','last'),store('args.k',f'resp{s}'),macro(path+'apply'))
    fn(path+'apply',f'$function jade:s{s}/claim/$(t)_$(k)')
fn('waiting',call('hud'),cond('timer:..14','return 0'),
   *[f'execute if score #pending{s} jade matches 1 unless entity {player(s)} run '+call(f's{s}/botreply') for s in S],
   *[cond(f'timer:..199 pending{s}:1','return 0') for s in S],
   *[cond(f'turn:{s}','return run '+call(f's{s}/resolve')) for s in S])

for folder,kind in [(dp,'Data'),(rp,'Resources')]:
    with zipfile.ZipFile(out/f'JadeMahjong-26.2-{kind}.zip','w',8) as z:
        for p in sorted(folder.rglob('*')):
            if p.is_file():z.write(p,p.relative_to(folder).as_posix())

# Run a bot-only game inside Mojang's vanilla GameTest harness.
test=Path('testpacks/check')
if test.exists():shutil.rmtree(test)
shutil.copytree(dp,test)
write(test/'data/jade/test_instance/check.json',js(dict(type='minecraft:function',environment='jade:test',function='minecraft:always_pass',max_ticks=10,required=True,setup_ticks=100,structure='minecraft:empty')))
write(test/'data/jade/test_environment/test.json',js(dict(type='minecraft:all_of',definitions=[
    dict(type='minecraft:game_rules',rules={'minecraft:max_command_sequence_length':3000000}),
    dict(type='minecraft:function',setup='jade:test')])))
dp=test
fn('test',call('load'),'forceload add 8 8','schedule function jade:run 60t')
fn('run','execute positioned 8 80 8 run function jade:simulate')
fn('simulate',call('place'),call('start'),
   'execute store result score #hidden jade if entity @e[type=item_display,nbt={item:{components:{"minecraft:item_model":"jade_mahjong:tile_34"}}},distance=..5]',
   'execute if score #hidden jade matches 0 if data storage jade:g text0[13] if data storage jade:g text1[12] if data storage jade:g text2[12] if data storage jade:g text3[12] run say JADE_FACES',
   'execute store result score #chairs jade if entity @e[type=interaction,tag=jade.k2,distance=2.35..2.36,nbt={width:0.609f,height:0.868f}]',
   'execute store result score #piecesize jade run data get entity @e[tag=jade.tile0_0,limit=1] transformation.scale[1] 1000',
   'execute if score #chairs jade matches 4 if score #piecesize jade matches 270 run say JADE_SCALE',
   'execute store result score #pieces jade if entity @e[type=item_display,tag=jade.all,distance=..5]',
   'execute if score #pieces jade matches 58 run say JADE_MODELS',
   'execute if score #left jade matches 83 if score #slot jade matches 14 run say JADE_DEALT',
   setv('pick',0),op('pick','slot0_0'),call('s0/discard'),'execute if entity @e[tag=jade.preview,distance=..5] run say JADE_PREVIEW',
   *[call('fast') for i in range(200)],
   call('history'),'execute store result score #dialog jade run function jade:show_river with storage jade:g page',
   'execute if score #dialog jade matches 1 if data storage jade:g page.body[7] run say JADE_DIALOG',
   'execute store result storage jade:g phase int 1 run scoreboard players get #phase jade',
   'execute store result storage jade:g left int 1 run scoreboard players get #left jade',
   'execute if score #phase jade matches 3 run say JADE_FINISHED',
   'execute unless entity @e[type=item_display,nbt={item:{components:{"minecraft:item_model":"jade_mahjong:tile_34"}}},distance=..5] run say JADE_REVEALED',
   'execute unless score #phase jade matches 3 run say JADE_FAILED',
   'execute store result score #pieces jade if entity @e[type=item_display,tag=jade.all,distance=..5]',
   op('pieces','left','+='),'execute if score #pieces jade matches 141 run say JADE_CONSERVED',
   call('test_melds'),call('test_hints'),call('test_modes'),call('close'),'execute unless entity @e[tag=jade.all,distance=..5] run say JADE_CLEAN')
fn('fast',cond('phase:3','return 0'),setv('timer',1199),call('step'))
def hand(cards):return [setv(f'h0_{i}',cards.count(i)) for i in T]
def counts(cards):return [setv(f'c{i}',cards.count(i)) for i in T]
fn('test_modes',setv('phase',3),setv('key',22),call('choose'),setv('phase',1),setv('key',24),call('choose'),
   cond('mode:1','say JADE_LOCK'),call('s0/init_hints'),setv('left',20),setv('turn',3),
   *hand([1,2,9,10,11,20,21,22,25,25,25,30,30]),setv('last',0),call('s0/options'),
   cond('ok0_7:0 ok0_12:1','say JADE_STRICT'),
   *hand([1,2,9,10,11,20,21,22,31,31,31,30,30]),call('s0/options'),
   cond('ok0_7:1','say JADE_VALID_RON'),setv('out0_3',1),call('s0/options'),
   cond('ok0_7:0 fur0:1','say JADE_BLOCK_RON'),setv('mode',3),call('s0/options'),
   cond('ok0_7:0 ok0_12:1','say JADE_ONLY_DRAW'),
   setv('mode',2),setv('lack0',2),setv('must0',1),setv('pick',6),call('s0/check_pick'),
   cond('blocked:1','say JADE_LACK'),setv('must0',0),call('s0/options'),
   cond('ok0_12:0','say JADE_NO_CHI'),
   *[call(f'test_game{i}') for i in (1,2,3)])
for i in (1,2,3):
    fn(f'test_game{i}',setv('phase',3),setv('key',21+i),call('choose'),call('start'),
       cond(f'mode:{i} left:{55 if i==2 else 83}',setv('dealt',i)),
       *[call('fast') for _ in range(210)],
       cond(f'phase:3 dealt:{i}',f'say JADE_MODE{i}'))
fn('test_hints',call('s0/init_hints'),setv('left',20),setv('turn',0),
   *hand([1,2,9,10,11,20,21,22,25,25,25,30,30,0]),setv('pick',0),call('s0/preview'),
   cond('ready:2 fur0:1 h0_0:1 out0_0:0','say JADE_PREVIEW_WAIT'),
   setv('h0_0',0),setv('out0_3',1),data('river0','[]'),call('s0/waits'),
   cond('ready:2 fur0:1','say JADE_FURITEN'),
   setv('out0_3',0),call('s0/waits'),call('s0/passed'),
   cond('temp0:1 fur0:0','say JADE_PASS'),
   setv('last',0),setv('ron',1),add('c0',1),call('s0/judge'),
   cond('yaku:0','say JADE_NO_YAKU'),
   call('s0/tsumo_hint'),cond('yaku:1','say JADE_MENZEN'),
   *counts([1,2,3,9,10,11,20,21,22,24,25,26,30,30]),setv('last',3),setv('ron',1),call('s0/judge'),
   cond('yaku:1','say JADE_PINFU'),
   *hand([0,0,3,3,9,9,11,11,16,16,21,21,31]),call('s0/waits'),
   cond('ready:1','say JADE_PAIRS'),
   *hand([0,1,2,3,4,5,6,7,8,31]),setv('usedtile0_31',3),call('s0/waits'),
   cond('ready:0','say JADE_FIFTH'),
   data('wall','[31]'),setv('left',1),setv('usedtile0_31',0),call('s0/draw'),
   cond('temp0:0','say JADE_RESET'))
fn('test_melds','kill @e[tag=jade.round,distance=..5]',setv('left',16),data('wall',js(list(range(16)))),
   setv('tested',0),setv('located',0),*[call(f'test_meld{s}') for s in S],
   cond('tested:4 located:84','say JADE_MELDS'))
for s in S:
    def positions(groups):
        x=1064
        checks=[]
        for i,count in groups:
            for _ in range(count):
                at=loc(str(x/1000),1.029,1.82)
                target=f'@e[tag=jade.meld{s}_{len(checks)},distance=..0.001,nbt={{item:{{components:{{"minecraft:item_model":"jade_mahjong:tile_{i}"}}}}}}]'
                checks.append(rot(s,f'execute positioned {at} if entity {target} run '+add('located',1)))
                x-=106
            x-=30
        return checks
    fn(f'test_meld{s}',setv('turn',s),data(f'melds{s}','[]'),
       *[setv(f'h{s}_{i}',0) for i in T],
       setv(f'h{s}_31',2),setv(f'h{s}_32',3),setv(f'h{s}_33',4),setv(f'h{s}_10',2),
       call(f's{s}/claim/31_9'),call(f's{s}/claim/10_9'),*positions([(31,3),(10,3)]),
       call(f's{s}/claim/32_8'),
       setv(f'h{s}_31',1),setv('can31',1),call(f's{s}/kong/31'),
       setv('can33',4),call(f's{s}/kong/33'),
       *positions([(31,4),(10,3),(32,4),(33,4)]),
       f'execute store result score #meldcount jade if entity @e[tag=jade.meld{s},distance=..4]',
       f'execute if score #meldcount jade matches 15 if entity @e[tag=jade.meld{s}_0,x_rotation=-90..-90] run '+add('tested',1))
