"""The eye's verdicts on the 450 dips of look.csv (sheets of bright_sheet.py) -> verdicts.csv, and every dip of the stars kept -> ev-in.csv"""
import pandas as pd
R=lambda s:{int(x) for x in s.split()}
UN=R('72 98 106 116 103 125 137 139 143 148 150 156 163 164 168 171 174 176 177 180 188 190 193 195 197 198 199 202 206 207 208 209 212 217 226 232 236 237 238 239 240 241 242 244 246 248 249 250 252 256 259 260 261 264 265 268 269 278 235 262 286 291 294 295 297 298 299 300 305 312 314 318 323 327 334 335 336 342 344 345 346 348 347 340 282 283 284 288 306 316 343 351 353 354 358 360 361 363 364 365 366 367 369 372 374 379 381 382 383 387 393 403 407 408 415 418 420 422 424 426 432 438 443 448')
EC=R('213 214 210 218 219 221 222 223 224 225 228 229 230 231 234 243 247 253 254 257 258 266 263 275 279 274 255 233 285 289 292 293 302 303 308 309 310 317 325 331 349 321 307 332 350 352 359 376 398 406 428')
d=pd.read_csv('look.csv');d['eye']=['unsure' if k in UN else 'eclipse' if (k<210 and k not in(172,194)) or k in EC else 'no' for k in d.k];print(d.eye.value_counts().to_dict());d.to_csv('verdicts.csv',index=False)
a=pd.read_csv('look-all.csv');a=a[a.row.isin(d[d.eye!='no'].row)];a['eye']=a.row.map(d.set_index('row').eye);a=a.sort_values('sn',ascending=False).drop_duplicates(['row','f']);a['w']=a.w.clip(upper=130);a.to_csv('ev-in.csv',index=False);print(len(a),a.row.nunique())
