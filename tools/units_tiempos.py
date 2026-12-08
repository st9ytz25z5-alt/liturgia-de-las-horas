"""Tramos del PDF para el propio del tiempo fuera de diciembre (Navidad en enero, Cuaresma, Semana Santa,
Pascua) y las solemnidades del Señor movibles. (página del visor, y inicial, página final, y final):
la y es la del título del día menos 3 puntos, sacada de los rótulos de 12,6 pt (14,9 pt en el Propio de solemnidades)."""
UNITS={
 # --- Salmodia complementaria de la Hora intermedia (series I-III: Tercia, Sexta, Nona) ---
 'psal-compl':(1452,379,1467,19),
 # --- Tiempo de Navidad (25 dic.-Bautismo) ---
 'navidad':(1467,19,1533,61),'nav-0101':(1533,61,1597,19),'epifania':(1597,19,1659,438),
 'nav-1226':(3477,28,3518,28),'nav-1227':(3518,28,3561,28),'nav-1228':(3561,28,3603,24),
 'nav-1229':(3603,24,3647,24),'nav-1230':(3647,24,3689,24),'nav-1231':(3689,24,3716,364),
 'sagrada-familia':(3716,364,3780,24),'nav-dom2':(3780,24,3842,24),'bautismo':(3842,24,3911,31),
 'nav-0102':(3911,31,3936,31),'nav-0103':(3936,31,3959,31),'nav-0104':(3959,31,3982,31),'nav-0105':(3982,31,4006,59),
 'nav-0106':(4006,59,4056,31),'nav-0107a':(4056,31,4086,60),'nav-0107':(4086,60,4111,31),'nav-0108':(4111,31,4156,31),
 'nav-0109':(4156,31,4246,31),'nav-0110':(4246,31,4316,31),'nav-0111':(4316,31,4368,31),'nav-0112':(4368,31,4396,60),
 # --- Solemnidades que suelen caer en Cuaresma ---
 'san-jose':(1659,438,1718,19),'anunciacion':(1718,19,1778,19),
 # --- Cuaresma ---
 'cua-ceniza':(4396,221,4449,31),'cua-0f5':(4449,31,4491,24),'cua-0f6':(4491,24,4534,31),'cua-0sab':(4534,31,4563,24),
 'cua-dom1':(4563,24,4609,24),'cua-dom2':(4609,24,4670,24),'cua-dom3':(4670,24,4733,24),'cua-dom4':(4733,24,4793,24),'cua-dom5':(4793,24,4856,31),
 'cua-f2':(4856,31,4964,237),'cua-f3':(4964,237,5073,113),'cua-f4':(5073,113,5185,405),'cua-f5':(5185,405,5298,24),
 'cua-f6':(5298,24,5407,363),'cua-sab':(5407,363,5477,274),
 # --- Semana Santa y Triduo ---
 'ramos':(5477,274,5542,31),'ss-f2':(5542,31,5587,24),'ss-f3':(5587,24,5632,24),'ss-f4':(5632,24,5682,31),
 'ss-f5':(5682,31,5717,24),'ss-cena':(5717,24,5732,24),'viernes-santo':(5732,24,5782,31),'sabado-santo':(5782,31,5832,0),
 # --- Tiempo pascual ---
 'pascua':(1778,19,1828,19),
 'pas-oct-f2':(5835,24,5885,24),'pas-oct-f3':(5885,24,5932,24),'pas-oct-f4':(5932,24,5979,24),'pas-oct-f5':(5979,24,6026,24),
 'pas-oct-f6':(6026,24,6073,24),'pas-oct-sab':(6073,24,6103,24),
 'pas-dom2':(6103,24,6164,24),'pas-dom3':(6164,24,6224,24),'pas-dom4':(6224,24,6282,24),'pas-dom5':(6282,24,6342,24),
 'pas-dom6':(6342,24,6401,24),'pas-dom7':(6401,24,6462,31),
 'pas-f2':(6462,31,6557,51),'pas-f3':(6557,51,6653,438),'pas-f4':(6653,438,6755,51),'pas-f5':(6755,51,6850,59),
 'pas-f6':(6850,59,6949,59),'pas-sab':(6949,59,7010,24),
 'ascension':(1828,19,1892,19),
 'pas-6f6':(7011,71,7052,59),'pas-6sab':(7052,59,7080,224),'pas-7f2':(7080,224,7121,59),'pas-7f3':(7121,59,7159,59),
 'pas-7f4':(7159,59,7198,82),'pas-7f5':(7198,82,7238,59),'pas-7f6':(7238,59,7279,59),'pas-7sab':(7279,59,7303,194),
 'pentecostes':(1892,19,1957,19),
 # --- Solemnidades del Señor en el Tiempo ordinario ---
 'trinidad':(1957,19,2023,19),'corpus':(2023,19,2090,19),'sagrado-corazon':(2090,19,2148,19),'cristo-rey':(7305,0,7363,30),
}
