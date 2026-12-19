import 'package:flutter/material.dart';
import 'package:latlong2/latlong.dart';
import 'package:neshan_maps_flutter/map.dart';
import '../models/work_area.dart';
import '../services/work_area_store.dart';
import '../services/location_service.dart';
import '../services/app_settings_service.dart';
import '../utils/constants.dart';

class WorkAreaManagerScreen extends StatefulWidget {
  final bool selectMode;
  const WorkAreaManagerScreen({super.key, this.selectMode = false});
  @override
  State<WorkAreaManagerScreen> createState() => _WorkAreaManagerScreenState();
}
class _WorkAreaManagerScreenState extends State<WorkAreaManagerScreen> {
  Future<void> _edit([WorkArea? area]) async {
    final result = await Navigator.of(context).push<WorkArea>(MaterialPageRoute(builder: (_) => WorkAreaDrawScreen(existing: area)));
    if (result == null || !mounted) return;
    await WorkAreaStore.save(result);
    if (!mounted) return;
    setState(() {});
    if (widget.selectMode) Navigator.of(context).pop(result);
  }
  Future<void> _delete(WorkArea area) async {
    final ok = await showDialog<bool>(context: context, builder: (context) => AlertDialog(
      title: const Text('حذف محدوده'), content: Text('محدوده «' + area.name + '» حذف شود؟'),
      actions: [
        TextButton(onPressed: () => Navigator.pop(context,false), child: const Text('انصراف')),
        FilledButton(onPressed: () => Navigator.pop(context,true), child: const Text('حذف')),
      ],
    ));
    if (ok == true) { await WorkAreaStore.delete(area.id); if (mounted) setState(() {}); }
  }
  @override
  Widget build(BuildContext context) {
    final areas = WorkAreaStore.all(), selected = WorkAreaStore.todayId;
    final theme = Theme.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(widget.selectMode ? 'انتخاب محدوده کاری' : 'محدوده‌های کاری')),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => _edit(), backgroundColor: AppColors.primaryTeal,
        icon: const Icon(Icons.draw_outlined,color:Colors.white),
        label: const Text('ترسیم محدوده',style:TextStyle(color:Colors.white)),
      ),
      body: areas.isEmpty ? Center(child: Padding(padding: const EdgeInsets.all(24),
        child: Column(mainAxisSize:MainAxisSize.min,children:[
          Icon(Icons.map_outlined,size:54,color:theme.colorScheme.onSurface.withOpacity(.35)),
          const SizedBox(height:12), const Text('هنوز محدوده‌ای ذخیره نشده است.'),
          const SizedBox(height:6), Text('محدوده را با مستطیل یا ترسیم آزاد روی نقشه مشخص کن.',textAlign:TextAlign.center,
            style:TextStyle(color:theme.colorScheme.onSurface.withOpacity(.6))),
          const SizedBox(height:16), FilledButton.icon(onPressed:()=>_edit(),icon:const Icon(Icons.add),label:const Text('ساخت اولین محدوده')),
        ])))
      : ListView(padding:const EdgeInsets.fromLTRB(16,16,16,100),children:[
          Text('مرزها دستی و متعلق به خودت هستند؛ به مناطق شهرداری یا مرز رسمی اپ‌های پیک منتسب نیستند.',
            style:TextStyle(color:theme.colorScheme.onSurface.withOpacity(.62),fontSize:12)),
          const SizedBox(height:12),
          for(final area in areas) Card(child:ListTile(
            leading:Icon(Icons.polyline,color:area.id==selected?AppColors.primaryTeal:theme.colorScheme.onSurfaceVariant),
            title:Text(area.name,maxLines:1,overflow:TextOverflow.ellipsis),
            subtitle:Text('ترسیم‌شده توسط کاربر · '+area.points.length.toString()+' نقطه'+(area.id==selected?' · انتخاب امروز':'')),
            onTap:widget.selectMode?()=>Navigator.of(context).pop(area):()=>_edit(area),
            trailing:PopupMenuButton<String>(
              onSelected:(v){if(v=='edit')_edit(area);if(v=='delete')_delete(area);},
              itemBuilder:(_)=>const[
                PopupMenuItem(value:'edit',child:Text('ویرایش')),
                PopupMenuItem(value:'delete',child:Text('حذف')),
              ],
            ),
          )),
        ]),
    );
  }
}

enum _DrawingMode { rectangle, freehand }
class WorkAreaDrawScreen extends StatefulWidget {
  final WorkArea? existing;
  const WorkAreaDrawScreen({super.key,this.existing});
  @override
  State<WorkAreaDrawScreen> createState()=>_WorkAreaDrawScreenState();
}
class _WorkAreaDrawScreenState extends State<WorkAreaDrawScreen> {
  static const _mapKey=String.fromEnvironment('NESHAN_WEB_MAP_KEY');
  final NeshanMapController _controller=NeshanMapController();
  final _name=TextEditingController();
  GeoPoint _center=const GeoPoint(35.7219,51.3347);
  GeoPoint? _first;
  List<GeoPoint> _points=[];
  _DrawingMode _mode=_DrawingMode.rectangle;
  bool _recording=false;
  bool _mapReady=false;
  String? _error;
  @override
  void initState(){
    super.initState();
    final a=widget.existing;
    if(a!=null){_name.text=a.name;_points=List.of(a.points);_center=a.center;}
    _initializeMap();
  }
  @override
  void dispose(){_name.dispose();_controller.dispose();super.dispose();}
  Future<void> _initializeMap() async {
    if (widget.existing == null) {
      try {
        final position = await LocationService.getCurrentPosition()
            .timeout(const Duration(seconds: 9), onTimeout: () => null);
        if (position != null && mounted) {
          _center = GeoPoint(position.latitude, position.longitude);
        } else {
          final fallback = AppSettingsService.lastKnownLocation() ??
              AppSettingsService.manualCityCoords();
          if (fallback != null) _center = fallback;
        }
      } catch (_) {}
    }
    try {
      await _controller.ready.timeout(const Duration(seconds: 15));
      if (!mounted) return;
      setState(() => _mapReady = true);
      _controller.moveToLocation(_center.latitude, _center.longitude, zoom: 15);
      _refreshDraftShapes();
    } catch (_) {
      if (mounted) setState(() => _error =
          'نقشه آماده نشد؛ اتصال اینترنت و کلید Web نشان را بررسی کن.');
    }
  }

  Future<void> _locateMe() async {
    final position = await LocationService.getCurrentPosition()
        .timeout(const Duration(seconds: 9), onTimeout: () => null);
    if (!mounted) return;
    if (position == null) {
      setState(() => _error =
          'موقعیت تازه دریافت نشد؛ آخرین موقعیت ذخیره‌شده را بررسی کن.');
      return;
    }
    final point = GeoPoint(position.latitude, position.longitude);
    setState(() { _center = point; _error = null; });
    if (_mapReady) _controller.moveToLocation(point.latitude, point.longitude, zoom: 16);
    _refreshDraftShapes();
  }

  void _refreshDraftShapes() {
    if (!_mapReady) return;
    List<GeoPoint> preview = [];
    var dashed = false;
    if (_mode == _DrawingMode.rectangle && _first != null) {
      final corners = WorkAreaGeometry.rectangle(_first!, _center);
      preview = [...corners, corners.first];
      dashed = true;
    } else if (_mode == _DrawingMode.freehand) {
      preview = List<GeoPoint>.of(_points);
      if (_recording &&
          (preview.isEmpty ||
              WorkAreaGeometry.distanceMeters(preview.last, _center) > 1)) {
        preview.add(_center);
      }
    } else {
      preview = List<GeoPoint>.of(_points);
      if (WorkAreaGeometry.isValid(preview)) preview.add(preview.first);
    }

    if (preview.length >= 2) {
      _controller.updatePolylines([
        NeshanPolyline(
          id: 'work-area-draft-line',
          coordinates: preview.map((p) => LatLng(p.latitude, p.longitude)).toList(),
          color: dashed ? AppColors.accentOrange : AppColors.primaryTeal,
          width: 5,
          isDashed: dashed,
        ),
      ]);
    } else {
      _controller.clearPolylines();
    }

    if (WorkAreaGeometry.isValid(_points)) {
      _controller.updatePolygons([
        NeshanPolygon(
          id: 'draft-work-area',
          coordinates: _points.map((p) => LatLng(p.latitude, p.longitude)).toList(),
          fillColor: AppColors.primaryTeal,
          fillOpacity: .22,
          strokeColor: AppColors.primaryTeal,
          strokeWidth: 3,
        ),
      ]);
    } else {
      _controller.clearPolygons();
    }
  }

  void _centerChanged(double lat,double lng){
    final p=GeoPoint(lat,lng);
    setState((){
      _center=p;
      if(_recording&&(_points.isEmpty||WorkAreaGeometry.distanceMeters(_points.last,p)>=18)&&_points.length<250)_points.add(p);
    });
    _refreshDraftShapes();
  }
  void _corner(){
    setState((){
      if(_first==null){_first=_center;_error=null;}
      else{_points=WorkAreaGeometry.rectangle(_first!,_center);_first=null;_error=WorkAreaGeometry.isValid(_points)?null:'دو گوشه باید فاصله و مساحت معنادار داشته باشند.';}
    });
    _refreshDraftShapes();
  }
  void _record(){
    setState((){
      if(_recording){
        if(_points.isEmpty||WorkAreaGeometry.distanceMeters(_points.last,_center)>1){if(_points.length<250)_points.add(_center);}
        _points=WorkAreaGeometry.simplify(_points);_recording=false;
        _error=WorkAreaGeometry.isValid(_points)?null:'نقشه را دور مرز حرکت بده تا حداقل سه نقطه ثبت شود.';
      }else{_points=[_center];_first=null;_recording=true;_error=null;}
    });
    _refreshDraftShapes();
  }
  void _clearDraft(){
    setState(() {_points=[];_first=null;_recording=false;_error=null;});
    if (_mapReady) { _controller.clearPolygons(); _controller.clearPolylines(); }
  }
  void _save(){
    final name=_name.text.trim();
    if(name.isEmpty){setState(()=>_error='برای محدوده یک نام بنویس.');return;}
    if(!WorkAreaGeometry.isValid(_points)){setState(()=>_error='ابتدا محدوده را با مستطیل یا ترسیم آزاد کامل کن.');return;}
    Navigator.of(context).pop(WorkArea(
      id:widget.existing?.id??DateTime.now().microsecondsSinceEpoch.toString(),
      name:name,points:List.unmodifiable(_points),createdAt:widget.existing?.createdAt??DateTime.now(),source:'user_drawn',
    ));
  }
  List<NeshanPolygon> get _polygons=>const [];
  @override
  Widget build(BuildContext context){
    final theme=Theme.of(context);
    return Scaffold(
      appBar:AppBar(title:Text(widget.existing==null?'ترسیم محدوده کاری':'ویرایش محدوده کاری')),
      body:SafeArea(child:Column(children:[
        Padding(padding:const EdgeInsets.fromLTRB(16,8,16,8),child:TextField(controller:_name,decoration:const InputDecoration(labelText:'نام محدوده',hintText:'مثلاً پیروزی'))),
        Padding(padding:const EdgeInsets.symmetric(horizontal:16),child:SegmentedButton<_DrawingMode>(
          segments:const[
            ButtonSegment(value:_DrawingMode.rectangle,label:Text('مستطیل'),icon:Icon(Icons.crop_square)),
            ButtonSegment(value:_DrawingMode.freehand,label:Text('ترسیم آزاد'),icon:Icon(Icons.gesture)),
          ],
          selected:{_mode},onSelectionChanged:(v)=>setState(() {_mode=v.first;_first=null;_recording=false;_error=null;}),
        )),
        const SizedBox(height:8),
        Expanded(child:Stack(children:[
          if (_mapKey.isEmpty)
            const Center(child: Padding(
              padding: EdgeInsets.all(24),
              child: Text('کلید Web نقشه نشان تنظیم نشده است.',
                textAlign: TextAlign.center,
                style: TextStyle(color: Colors.white)),
            ))
          else
            NeshanMap(
              mapKey:_mapKey,controller:_controller,
              config:NeshanMapConfig(initialCenter:LatLng(_center.latitude,_center.longitude),initialZoom:14),
              onLocationChanged:_centerChanged,
              onError:(message,exception,stack){if(mounted)setState(()=>_error='بارگذاری نقشه ناموفق بود: '+message);},
            ),
          const IgnorePointer(child:Center(child:DecoratedBox(
            decoration:BoxDecoration(
              color:Color(0xAA0D1B2A),shape:BoxShape.circle,
              border:Border.fromBorderSide(BorderSide(color:Colors.white,width:1.5)),
            ),
            child:SizedBox(width:24,height:24,child:Center(
              child:Icon(Icons.add,color:Color(0xFFFFC107),size:18),
            )),
          ))),
          Positioned(
            right: 12, top: 76,
            child: FloatingActionButton.small(
              heroTag: 'work-area-locate',
              onPressed: _locateMe,
              backgroundColor: AppColors.darkNavy,
              foregroundColor: Colors.white,
              child: const Icon(Icons.my_location),
            ),
          ),
          Positioned(top:12,left:12,right:12,child:IgnorePointer(child:Container(
            padding:const EdgeInsets.all(10),
            decoration:BoxDecoration(color:AppColors.darkNavy.withOpacity(.88),borderRadius:BorderRadius.circular(12)),
            child:Text(
              _mode==_DrawingMode.rectangle
                ?(_first==null?'نقشه را جابه‌جا کن و گوشه اول را ثبت کن.':'نقشه را جابه‌جا کن و گوشه دوم را ثبت کن.')
                :(_recording?'در حال ثبت مسیر مرز؛ نقشه را دور محدوده حرکت بده.':'شروع را بزن و نقشه را دور مرز محدوده حرکت بده.'),
              textAlign:TextAlign.center,style:const TextStyle(color:Colors.white,fontSize:12),
            ),
          ))),
        ])),
        Container(width:double.infinity,padding:const EdgeInsets.all(14),
          decoration:BoxDecoration(color:theme.colorScheme.surface,borderRadius:const BorderRadius.vertical(top:Radius.circular(18))),
          child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
            if(!_mapReady && _mapKey.isNotEmpty) const Padding(padding:EdgeInsets.only(bottom:8),child:Text('در حال آماده‌سازی نقشه...',textAlign:TextAlign.center,style:TextStyle(fontSize:11))),
            if(_error!=null)Padding(padding:const EdgeInsets.only(bottom:8),child:Text(_error!,style:const TextStyle(color:AppColors.errorRed,fontSize:12))),
            if(_mode==_DrawingMode.rectangle)
              FilledButton.icon(onPressed:_corner,icon:const Icon(Icons.location_searching),label:Text(_first==null?'ثبت گوشه اول':'ثبت گوشه دوم'))
            else
              FilledButton.icon(onPressed:_record,icon:Icon(_recording?Icons.stop:Icons.fiber_manual_record),
                label:Text(_recording?'پایان ترسیم آزاد ('+_points.length.toString()+' نقطه)':'شروع ترسیم آزاد'),
                style:FilledButton.styleFrom(backgroundColor:_recording?AppColors.errorRed:AppColors.primaryTeal)),
            Row(children:[
              TextButton.icon(onPressed:(_points.isEmpty&&_first==null)?null:_clearDraft,
                icon:const Icon(Icons.undo),label:const Text('پاک‌کردن ترسیم')),
              const Spacer(),FilledButton(onPressed:_save,child:const Text('ذخیره محدوده')),
            ]),
            Text('مرز این محدوده دستی است و به‌عنوان مرز رسمی شهرداری یا اپ پیک معرفی نمی‌شود.',
              textAlign:TextAlign.center,style:TextStyle(fontSize:10,color:theme.colorScheme.onSurface.withOpacity(.55))),
          ]),
        ),
      ])),
    );
  }
}
