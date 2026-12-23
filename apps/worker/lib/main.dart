import 'dart:io';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'verification.dart';

void main() => runApp(const WorkerApp());
class WorkerApp extends StatefulWidget {
  const WorkerApp({super.key});
  @override State<WorkerApp> createState() => _WorkerAppState();
}
class _WorkerAppState extends State<WorkerApp> {
  int tab=0;
  bool dark=false, supervisor=false, submitted=false, reviewed=false;
  String language='English', notice='';
  XFile? photo;
  final spoken=TextEditingController(), observed=TextEditingController(), chat=TextEditingController();
  final messages=<String>[];
  Verdict verdict=Verdict.missing;
  @override void dispose(){spoken.dispose();observed.dispose();chat.dispose();super.dispose();}
  Future<void> capture(ImageSource source) async {
    try {
      final file=await ImagePicker().pickImage(source:source,maxWidth:1600);
      if(!mounted || file==null)return;
      setState((){photo=file; observed.clear(); verdict=Verdict.missing; submitted=false; reviewed=false; notice='Image attached. Enter the visible reading manually.';});
    } catch (_) {if(mounted)setState(()=>notice='Camera or gallery unavailable. Check permissions.');}
  }
  void invalidate(){setState((){verdict=Verdict.missing;submitted=false;reviewed=false;});}
  Widget action(String label, VoidCallback? fn)=>FilledButton(onPressed:fn,child:Text(label));
  Widget panel(String title, String body)=>Card(child:Padding(padding:const EdgeInsets.all(18),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[Text(title,style:const TextStyle(fontSize:19,fontWeight:FontWeight.bold)),const SizedBox(height:8),Text(body)])));
  Widget page(List<Widget> children)=>ListView(padding:const EdgeInsets.all(20),children:children.map((w)=>Padding(padding:const EdgeInsets.only(bottom:12),child:w)).toList());
  Widget home()=>page([const Text('Work smarter.\nVerify reality.',style:TextStyle(fontSize:32,fontWeight:FontWeight.bold)),panel('Your inspection','Motor M01 · Demonstration task'),action('Continue inspection',()=>setState(()=>tab=3)),action('Capture equipment',()=>setState(()=>tab=2)),panel('Equipment condition','Live telemetry unavailable. No safety determination.'),panel('Digital twin / AR','Native integration pending.')]);
  Widget assistant()=>page([panel('W-Ai Assistant','Local demonstration only. No AI or speech provider connected.'),...messages.map((m)=>panel('Conversation',m)),TextField(controller:chat,decoration:const InputDecoration(labelText:'Ask a question')),action('Send',(){if(chat.text.trim().isEmpty)return;setState((){messages.add('You: '+chat.text+'\nW-Ai: Live AI unavailable. Use Tasks to record and verify evidence.');chat.clear();});})]);
  Widget scan()=>page([panel('Capture evidence','Capture or import an image. Equipment identity is manually selected for this demonstration.'),action('Open camera',()=>capture(ImageSource.camera)),action('Choose photo',()=>capture(ImageSource.gallery)),if(photo!=null)Image.file(File(photo!.path),height:240,fit:BoxFit.contain),Text(notice),action('Continue to task',photo==null?null:()=>setState(()=>tab=3))]);
  Widget tasks()=>page([panel('Motor M01 inspection','Demonstration only. Record comparable readings from the same equipment and time. Agreement does not establish safety.'),TextField(controller:spoken,onChanged:(_)=>invalidate(),keyboardType:const TextInputType.numberWithOptions(decimal:true,signed:true),decoration:const InputDecoration(labelText:'Worker observation (°C)')),TextField(controller:observed,onChanged:(_)=>invalidate(),keyboardType:const TextInputType.numberWithOptions(decimal:true,signed:true),decoration:const InputDecoration(labelText:'Manually read image value (°C)')),Text(photo==null?'Evidence missing':'Photo attached'),action('Check readings',submitted?null:()=>setState(()=>verdict=photo==null?Verdict.missing:verifyTemperature(spoken.text,observed.text))),panel('Verification',verdict.name),if(verdict==Verdict.contradiction)panel('Clarification required','Check equipment, units and time; correct the observation or request human review.'),action('Submit demo report',photo!=null && (verdict==Verdict.consistent || verdict==Verdict.contradiction) && !submitted?()=>setState(()=>submitted=true):null),if(submitted)panel('Report',reviewed?'Demo review recorded':'Awaiting demo supervisor review'),if(supervisor && submitted && !reviewed)action('Record demo review',()=>setState(()=>reviewed=true))]);
  Widget profile()=>page([panel('Profile','Local demo account · No production authentication'),SwitchListTile(title:const Text('Dark appearance'),value:dark,onChanged:(v)=>setState(()=>dark=v)),SwitchListTile(title:const Text('Demo supervisor role'),value:supervisor,onChanged:(v)=>setState(()=>supervisor=v)),DropdownButtonFormField<String>(value:language,decoration:const InputDecoration(labelText:'Preferred language (translation pending)'),items:['English','Hindi','Marathi'].map((s)=>DropdownMenuItem(value:s,child:Text(s))).toList(),onChanged:(v)=>setState(()=>language=v??'English')),action('Reset demo',()=>setState((){photo=null;spoken.clear();observed.clear();chat.clear();messages.clear();submitted=false;reviewed=false;verdict=Verdict.missing;notice='';}))]);
  @override Widget build(BuildContext context)=>MaterialApp(debugShowCheckedModeBanner:false,title:'W-Ai',theme:ThemeData(useMaterial3:true,colorSchemeSeed:const Color(0xff2563eb),brightness:dark?Brightness.dark:Brightness.light),home:Scaffold(appBar:AppBar(title:const Text('W-Ai'),actions:const [Padding(padding:EdgeInsets.all(12),child:Center(child:Text('DEMO')))]),body:SafeArea(child:[home,assistant,scan,tasks,profile][tab]()),bottomNavigationBar:NavigationBar(selectedIndex:tab,onDestinationSelected:(v)=>setState(()=>tab=v),destinations:const [NavigationDestination(icon:Icon(Icons.home_outlined),label:'Home'),NavigationDestination(icon:Icon(Icons.auto_awesome),label:'Assistant'),NavigationDestination(icon:Icon(Icons.camera_alt_outlined),label:'Scan'),NavigationDestination(icon:Icon(Icons.checklist),label:'Tasks'),NavigationDestination(icon:Icon(Icons.person_outline),label:'Profile')])));
}
