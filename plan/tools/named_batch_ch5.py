"""Complete reviewed first seven chapter-five reuse units, preserving one commit each."""
from pathlib import Path
import subprocess,sys
R=Path(__file__).resolve().parents[2]
items=[(6,177,'登记修正：被缚离地姿势误按含地影范围放大下移；只等比缩放并上移spriteBounds，保留原离地动作、像素、锚点与逻辑尺寸；复查零提示。'),(7,314,'登记修正：第8帧后视行走偏小，等比调整spriteBounds并保持原落点，修复高度和抖动；像素、锚点、逻辑尺寸不变，复查零提示。'),(8,452,'登记修正：第5/28帧跳跃脚底原误落在地影位置，按原空中姿态上移；第12帧修复横向偏移。剩余facing为脚本误报：放大核对脸均朝左，衣袖轮廓不对称，不镜像；保留提示，像素不变。'),(9,453,'登记修正：第1/3帧跃起落点偏低，按原版身体底沿上移spriteBounds，不把空中动作拉到地影；像素与锚点不变，复查零提示。'),(10,481,'脚本误报：蜘蛛细黑腿被下部去黑影算法误排，造成3像素foot差；原旧图完整、形态与原图一致，非人不按人脚修。保留原提示，不改像素或映射。'),(11,489,'脚本误报：第7帧透明翅膀淡出被alpha阈值当作高度不足；地面人物尺寸与其他帧一致，不应放大全帧。保留原提示，原像素与映射不变。'),(12,591,'登记修正：青蛙1/5/9帧旧登记把离体地影算进身体高度，等比校准；6/10/13帧只按原跳跃身体底沿上移，保留空中姿态，不画成人；像素、锚点、逻辑尺寸不变，复查零提示。')]
for seq,n,note in items:
 subprocess.run([sys.executable,str(R/'plan/tools/named_reuse.py'),str(n),note],check=True,cwd=R)
 subprocess.run([sys.executable,str(R/'plan/tools/named_card.py'),f'{seq:02d}',str(n),note],check=True,cwd=R)
 lock=R/'plan/locks/git.lock'
 with lock.open('x',encoding='utf-8') as f:f.write(f'仙剑98重制-立绘人物 P{seq:02d}')
 try:subprocess.run([sys.executable,str(R/'plan/tools/named_stage.py'),f'{seq:02d}','C2-sprites',f'C2-mgo{n}',f'mgo:{n}:',f'复核mgo{n}旧图并修正登记或记录误报'],check=True,cwd=R)
 finally:
  if lock.exists() and lock.read_text(encoding='utf-8')==f'仙剑98重制-立绘人物 P{seq:02d}':lock.unlink()
 print(f'P{seq:02d} mgo{n} committed',flush=True)
