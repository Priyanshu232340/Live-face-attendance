#include <stdio.h>
#include <stdlib.h>

struct Node_d
{
    struct Node_d *prev;
    int data;
    struct Node_d *next;
};
struct Node_s
{ 
    int data;
    struct Node_s*link;
};
int main()
{
    int n, i, x;
    struct Node_s *heads, *temps, *ptrs;
    struct Node_d *headd, *tempd, *ptrd;

    printf("Enter number of nodes: ");
    scanf("%d", &n);

    for (i = 1; i <=n; i++)
    {
        printf("Enter data: ");
        scanf("%d", &x);

        temps = (struct Node_s *)malloc(sizeof(struct Node_s));
        temps->data = x;
        if (i==1)
        {
           heads=temps;
           ptrs=temps;
        }
        else
        {
            ptrs->link = temps;
            ptrs = temps;
        }
    }
     ptrs->link=heads;
     int count=0;
     ptrs=heads;
    do
    {
      tempd = (struct Node_d *)malloc(sizeof(struct Node_d)); 
      tempd->data=ptrs->data;
      if(count==0)
    {
        headd=tempd;
        ptrd=tempd;
        count++;
    }
    else{
        ptrd->next=tempd;
        tempd->prev=ptrd;
        ptrd=tempd;
    }
    ptrs=ptrs->link;
    }
    while (ptrs!=heads);
    ptrd->next=headd;
    headd->prev=ptrd;
    ptrd=headd;
    do
    {
        printf("%d ", ptrd->data);
        ptrd = ptrd->next;
    }
    while (ptrd != headd);

    printf("\n");

    return 0;
}